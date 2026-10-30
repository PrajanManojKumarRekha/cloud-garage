import asyncio

import pytest

from app.api.repository_file_gatherer import (
    CREDENTIAL_UNAVAILABLE,
    MAX_FILE_BYTES,
    NOT_CONFIGURED,
    NOT_FOUND,
    NOT_READABLE,
    PROVIDER_FAILED,
    UNAVAILABLE,
    FetchBudget,
    FileContents,
    FileListing,
    FileSourceError,
    ListedFile,
    gather_repository_files,
)

PROJECT = "22222222-2222-2222-2222-222222222222"
OWNER = "11111111-1111-1111-1111-111111111111"


class FakeSource:
    """Answers from a dict: repository id -> {path: text}. Records what was asked."""

    def __init__(self, repositories, sizes=None, errors=None, skipped=None, truncated=(), delay=0.0):
        self.repositories = repositories
        self.sizes = sizes or {}
        self.errors = errors or {}  # (operation, repository id) -> error kind, or an exception
        self.skipped = skipped or {}  # path -> reason
        self.truncated = set(truncated)
        self.delay = delay
        self.listed = []
        self.reads = []  # (repository id, [paths])

    async def _pause(self, operation, repository_id):
        await asyncio.sleep(self.delay)
        error = self.errors.get((operation, repository_id))
        if isinstance(error, Exception):
            raise error
        if error:
            raise FileSourceError(error)

    async def list_files(self, project_id, repository_id, owner_id):
        assert (project_id, owner_id) == (PROJECT, OWNER)
        self.listed.append(repository_id)
        await self._pause("list", repository_id)
        files = self.repositories[repository_id]
        listed = [ListedFile(path, self.sizes.get(path, len(text))) for path, text in files.items()]
        return FileListing(listed, truncated=repository_id in self.truncated)

    async def read_files(self, project_id, repository_id, owner_id, paths):
        self.reads.append((repository_id, list(paths)))
        await self._pause("read", repository_id)
        files = self.repositories[repository_id]
        return FileContents(
            files={p: files[p] for p in paths if p not in self.skipped},
            skipped={p: self.skipped[p] for p in paths if p in self.skipped},
        )

    @property
    def read_paths(self):
        return [path for _, paths in self.reads for path in paths]


def repo(repository_id, name="app", provider="github"):
    return {"id": repository_id, "name": name, "provider": provider, "defaultBranch": "main"}


def component(repository_id, source_path):
    return {"id": "c-" + repository_id, "name": "api", "repositoryId": repository_id, "sourcePath": source_path}


def context(repositories, components=()):
    return {"project": {"name": "shop"}, "repositories": list(repositories), "components": list(components)}


async def gather(ctx, source, **budget):
    return await gather_repository_files(ctx, source, PROJECT, OWNER, FetchBudget(**budget))


def paths(result):
    return [item["path"] for item in result.files]


def text(n=10):
    return "x" * n


# --- the normal case ---


@pytest.mark.asyncio
async def test_reads_a_repositorys_files():
    source = FakeSource({"r1": {"a.py": "print('a')", "b.py": "print('b')"}})

    result = await gather(context([repo("r1")]), source)

    assert result.files == [{"path": "a.py", "content": "print('a')"}, {"path": "b.py", "content": "print('b')"}]
    assert result.warnings == []


@pytest.mark.asyncio
async def test_files_inside_a_components_source_path_come_first_then_shallow_before_deep():
    source = FakeSource({"r1": {
        "README.md": text(), "services/billing/a.py": text(), "services/orders/deep/x.py": text(),
        "services/orders/app.py": text(),
    }})

    result = await gather(context([repo("r1")], [component("r1", "services/orders")]), source)

    assert paths(result) == [
        "services/orders/app.py", "services/orders/deep/x.py", "README.md", "services/billing/a.py",
    ]


@pytest.mark.asyncio
async def test_a_blank_or_missing_source_path_gives_no_priority():
    source = FakeSource({"r1": {"z/deep/a.py": text(), "top.py": text()}})
    components = [component("r1", "  "), {"id": "c", "name": "n", "repositoryId": "r1"}]

    result = await gather(context([repo("r1")], components), source)

    assert paths(result) == ["top.py", "z/deep/a.py"]


@pytest.mark.asyncio
async def test_never_asks_for_junk_empty_or_oversize_files():
    source = FakeSource(
        {"r1": {"ok.py": text(), "node_modules/x.js": text(), "logo.png": text(), "empty.py": "", "big.py": text()}},
        sizes={"big.py": MAX_FILE_BYTES + 1, "empty.py": 0},
    )

    result = await gather(context([repo("r1")]), source)

    assert source.read_paths == ["ok.py"]
    assert paths(result) == ["ok.py"]
    assert result.warnings == []


@pytest.mark.asyncio
async def test_says_so_when_a_large_file_inside_a_source_folder_was_not_read():
    source = FakeSource({"r1": {"src/ok.py": text(), "src/big.py": text(), "other/big.py": text()}},
                        sizes={"src/big.py": MAX_FILE_BYTES + 1, "other/big.py": MAX_FILE_BYTES + 1})

    result = await gather(context([repo("r1")], [component("r1", "src")]), source)

    assert result.warnings == ['1 file in "app" was not read because it is over 100 KB.']


@pytest.mark.asyncio
async def test_reads_in_batches_of_twenty():
    source = FakeSource({"r1": {f"f{i:02}.py": text() for i in range(45)}})

    result = await gather(context([repo("r1")]), source, max_files=100)

    assert [len(batch) for _, batch in source.reads] == [20, 20, 5]
    assert len(result.files) == 45


# --- budgets ---


@pytest.mark.asyncio
async def test_the_file_cap_holds_across_batches_and_repositories():
    source = FakeSource({"a": {f"a{i:02}.py": text() for i in range(20)}, "b": {f"b{i:02}.py": text() for i in range(20)}})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source, max_files=25)

    assert len(source.read_paths) == 25
    assert len(result.files) == 25
    assert result.warnings == ["Stopped after 25 files; the analysis uses the files read so far."]


@pytest.mark.asyncio
async def test_only_the_first_repositories_are_read():
    source = FakeSource({str(i): {"a.py": text()} for i in range(5)})

    result = await gather(context([repo(str(i), f"r{i}") for i in range(5)]), source, max_repositories=3)

    assert source.listed == ["0", "1", "2"]
    assert result.warnings == ["Only the first 3 repositories were read."]


@pytest.mark.asyncio
async def test_repositories_that_components_use_are_read_first():
    source = FakeSource({"a": {"a.py": text()}, "b": {"b.py": text()}})

    await gather(context([repo("a", "one"), repo("b", "two")], [component("b", "src")]), source)

    assert source.listed == ["b", "a"]


@pytest.mark.asyncio
async def test_stops_when_the_time_is_up_and_keeps_what_was_read():
    class SlowSecond(FakeSource):
        async def list_files(self, project_id, repository_id, owner_id):
            if repository_id == "b":
                await asyncio.sleep(5)
            return await super().list_files(project_id, repository_id, owner_id)

    source = SlowSecond({"a": {"a.py": text()}, "b": {"b.py": text()}})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source, max_seconds=0.2)

    assert paths(result) == ["a/a.py"]
    assert result.warnings == ["Stopped reading repository files after 0.2 seconds; the analysis uses the 1 file read so far."]


@pytest.mark.asyncio
async def test_a_hung_source_cannot_hold_the_diagnosis_beyond_the_time_budget():
    source = FakeSource({"r1": {"a.py": text()}}, delay=5)

    result = await asyncio.wait_for(gather(context([repo("r1")]), source, max_seconds=0.1), timeout=2)

    assert result.files == []
    assert result.warnings == ["Stopped reading repository files after 0.1 seconds, so the analysis uses project details only."]


# --- several repositories ---


@pytest.mark.asyncio
async def test_paths_are_prefixed_with_the_repository_id_when_there_are_several():
    source = FakeSource({"id-a": {"README.md": "one"}, "id-b": {"README.md": "two"}})

    result = await gather(context([repo("id-a", "web"), repo("id-b", "api")]), source)

    assert result.files == [
        {"path": "id-a/README.md", "content": "one"},
        {"path": "id-b/README.md", "content": "two"},
    ]


@pytest.mark.asyncio
async def test_two_repositories_with_the_same_name_do_not_overwrite_each_other():
    source = FakeSource({"id-a": {"README.md": "one"}, "id-b": {"README.md": "two"}})

    result = await gather(context([repo("id-a", "app"), repo("id-b", "app")]), source)

    assert sorted(item["content"] for item in result.files) == ["one", "two"]
    assert len(set(paths(result))) == 2


@pytest.mark.asyncio
async def test_a_single_repository_keeps_plain_paths():
    source = FakeSource({"id-a": {"README.md": "one"}})

    result = await gather(context([repo("id-a", "app")]), source)

    assert paths(result) == ["README.md"]


# --- when things go wrong ---


@pytest.mark.asyncio
async def test_a_repository_without_a_working_credential_is_reported_and_the_next_one_is_still_read():
    source = FakeSource({"a": {"a.py": text()}, "b": {"b.py": text()}}, errors={("list", "a"): CREDENTIAL_UNAVAILABLE})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert paths(result) == ["b/b.py"]
    assert result.warnings == [
        'Files from "one" were not read because its connection needs to be set up again. '
        "Reconnect the repository and run a new diagnosis."
    ]


@pytest.mark.asyncio
async def test_a_repository_that_cannot_be_found_is_reported_and_the_next_one_is_still_read():
    source = FakeSource({"a": {"a.py": text()}, "b": {"b.py": text()}}, errors={("list", "a"): NOT_FOUND})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert paths(result) == ["b/b.py"]
    assert result.warnings == ['The repository "one" could not be found, so its files were not read.']


@pytest.mark.asyncio
@pytest.mark.parametrize("kind, message", [
    (PROVIDER_FAILED, 'Files from "one" could not be read because its hosting provider (GitHub or Bitbucket) '
                      "did not answer, so the analysis continues without them."),
    (NOT_READABLE, 'Files from "one" could not be read, so the analysis continues without them.'),
])
async def test_a_problem_with_one_repository_is_reported_and_the_next_one_is_still_read(kind, message):
    source = FakeSource({"a": {"a.py": text()}, "b": {"b.py": text()}}, errors={("list", "a"): kind})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert source.listed == ["a", "b"]
    assert paths(result) == ["b/b.py"]
    assert result.warnings == [message]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", [PROVIDER_FAILED, NOT_READABLE])
async def test_the_neutral_warnings_never_tell_the_user_to_reconnect(kind):
    source = FakeSource({"a": {"a.py": text()}}, errors={("list", "a"): kind})

    result = await gather(context([repo("a", "one")]), source)

    assert "reconnect" not in result.warnings[0].lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("kind, message", [
    (UNAVAILABLE, "Repository files could not be read right now because the service is unavailable, "
                  "so the analysis uses project details only."),
    (NOT_CONFIGURED, "Reading repository files is not set up on this server, so the analysis uses project details only."),
])
async def test_a_service_wide_problem_stops_everything_after_one_warning(kind, message):
    source = FakeSource({"a": {"a.py": text()}, "b": {"b.py": text()}}, errors={("list", "a"): kind})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert source.listed == ["a"]
    assert result.files == []
    assert result.warnings == [message]


@pytest.mark.asyncio
async def test_a_failure_while_reading_keeps_what_earlier_repositories_gave():
    source = FakeSource({"a": {"a.py": text()}, "b": {"b.py": text()}}, errors={("read", "b"): UNAVAILABLE})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert paths(result) == ["a/a.py"]
    assert len(result.warnings) == 1


@pytest.mark.asyncio
async def test_files_the_source_left_out_are_counted_in_one_warning():
    source = FakeSource({"r1": {"a.py": text(), "b.py": text(), "c.py": text()}}, skipped={"b.py": "binary", "c.py": "too_large"})

    result = await gather(context([repo("r1")]), source)

    assert paths(result) == ["a.py"]
    assert result.warnings == ["2 files could not be used (too large, not text, or missing)."]


@pytest.mark.asyncio
async def test_a_truncated_listing_is_mentioned():
    source = FakeSource({"r1": {"a.py": text()}}, truncated=["r1"])

    result = await gather(context([repo("r1")]), source)

    assert result.warnings == ['"app" has more files than could be listed, so some were not considered.']


@pytest.mark.asyncio
async def test_an_unexpected_error_never_escapes_and_earlier_files_are_kept():
    source = FakeSource({"a": {"a.py": text()}, "b": {"b.py": text()}}, errors={("list", "b"): RuntimeError("boom")})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert paths(result) == ["a/a.py"]
    assert result.warnings == ["Repository files could not be read, so the analysis uses project details only."]


# --- nothing to read ---


@pytest.mark.asyncio
@pytest.mark.parametrize("ctx", [None, {}, "nope", {"repositories": "x"}, {"repositories": [], "components": []}])
async def test_a_project_with_no_usable_repository_gets_one_clear_warning(ctx):
    source = FakeSource({})

    result = await gather(ctx, source)

    assert result.files == []
    assert result.warnings == ["The project has no linked repository, so the analysis uses project details only."]
    assert source.listed == []


@pytest.mark.asyncio
async def test_an_unsupported_provider_is_skipped_with_a_warning():
    source = FakeSource({})

    result = await gather(context([repo("r1", "legacy", "azure_repos")]), source)

    assert source.listed == []
    assert result.warnings == [
        'The repository "legacy" is hosted on azure_repos, which is not supported yet, so its files were not read.'
    ]


@pytest.mark.asyncio
async def test_a_repository_with_nothing_readable_says_so():
    source = FakeSource({"r1": {"logo.png": text(), "node_modules/a.js": text()}})

    result = await gather(context([repo("r1")]), source)

    assert result.files == []
    assert result.warnings == ["No readable source files were found, so the analysis uses project details only."]


@pytest.mark.asyncio
async def test_repository_names_in_warnings_are_made_safe():
    source = FakeSource({"r1": {}}, errors={("list", "r1"): NOT_FOUND})

    result = await gather(context([repo("r1", '<script>"x"</script>')]), source)

    assert "<" not in result.warnings[0] and '""' not in result.warnings[0]
    assert "script x /script" in result.warnings[0]
