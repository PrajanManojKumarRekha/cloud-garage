import asyncio

import pytest

from app.api.repository_file_gatherer import (
    CREDENTIAL_UNAVAILABLE,
    LISTING_FAILED,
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

    def __init__(self, repositories, sizes=None, errors=None, skipped=None, truncated=(), delay=0.0, linked=()):
        self.repositories = repositories
        self.linked = list(linked)  # what list_repositories answers when the context lists no repositories
        self.sizes = sizes or {}
        self.errors = errors or {}  # (operation, repository id) -> error kind, or an exception
        self.skipped = skipped or {}  # path -> reason
        self.truncated = set(truncated)
        self.delay = delay
        self.listed = []
        self.reads = []  # (repository id, [paths])
        self.refs = []  # (operation, repository id, ref or None)

    async def _pause(self, operation, repository_id):
        await asyncio.sleep(self.delay)
        error = self.errors.get((operation, repository_id))
        if isinstance(error, Exception):
            raise error
        if error:
            raise FileSourceError(error)

    async def list_repositories(self, project_id, owner_id):
        assert (project_id, owner_id) == (PROJECT, OWNER)
        self.listed.append("repositories")
        await self._pause("repositories", None)
        return list(self.linked)

    async def list_files(self, project_id, repository_id, owner_id, ref=None):
        assert (project_id, owner_id) == (PROJECT, OWNER)
        self.listed.append(repository_id)
        self.refs.append(("list", repository_id, ref))
        await self._pause("list", repository_id)
        files = self.repositories[repository_id]
        listed = [ListedFile(path, self.sizes.get(path, len(text))) for path, text in files.items()]
        return FileListing(listed, truncated=repository_id in self.truncated)

    async def read_files(self, project_id, repository_id, owner_id, paths, ref=None):
        self.reads.append((repository_id, list(paths)))
        self.refs.append(("read", repository_id, ref))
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


def component(repository_id, source_path="src"):
    return {"id": "c-" + repository_id, "name": "api", "repositoryId": repository_id, "sourcePath": source_path}


def context(repositories, components=None):
    """By default every repository has one component whose source folder is "src"."""
    if components is None:
        components = [component(r["id"]) for r in repositories]
    return {"project": {"name": "shop"}, "repositories": list(repositories), "components": list(components)}


def src(*names, content=None):
    """Files inside the default source folder: {"src/a.py": text, ...}."""
    return {f"src/{name}": content if content is not None else text() for name in names}


async def gather(ctx, source, **budget):
    goal = budget.pop("goal", "")
    return await gather_repository_files(ctx, source, PROJECT, OWNER, FetchBudget(**budget), goal=goal)


def paths(result):
    return [item["path"] for item in result.files]


def text(n=10):
    return "x" * n


# --- the normal case ---


@pytest.mark.asyncio
async def test_database_goal_selects_repository_code_before_unrelated_runtime_code():
    source = FakeSource({"r1": {
        "src/services/AuthService.java": text(), "src/services/OrderRepository.java": text(),
    }})
    result = await gather(context([repo("r1")]), source, goal="Investigate slow database queries", max_files=1)
    assert paths(result) == ["src/services/OrderRepository.java"]


@pytest.mark.asyncio
async def test_goal_relevance_keeps_other_components_represented():
    source = FakeSource({"r1": {
        "api/services/AQuery.java": text(), "api/services/BQuery.java": text(), "web/store/view.effects.ts": text(),
    }})
    result = await gather(context([repo("r1")], [component("r1", "api"), component("r1", "web")]),
                          source, goal="database query", max_files=2)
    # Both component folders have runtime/implementation code; relevance does not remove the web file.
    assert "api/services/AQuery.java" in paths(result)
    assert "web/store/view.effects.ts" in paths(result)


@pytest.mark.asyncio
async def test_reads_a_repositorys_files():
    source = FakeSource({"r1": {"src/a.py": "print('a')", "src/b.py": "print('b')"}})

    result = await gather(context([repo("r1")]), source)

    assert result.files == [
        {"path": "src/a.py", "content": "print('a')"}, {"path": "src/b.py", "content": "print('b')"},
    ]
    assert result.warnings == []


@pytest.mark.asyncio
async def test_only_files_inside_a_components_source_folder_are_read_shallow_first():
    source = FakeSource({"r1": {
        "README.md": text(), "services/billing/a.py": text(), "services/orders/deep/x.py": text(),
        "services/orders/app.py": text(),
    }})

    result = await gather(context([repo("r1")], [component("r1", "services/orders")]), source)

    assert source.read_paths == ["services/orders/app.py", "services/orders/deep/x.py"]
    assert paths(result) == ["services/orders/app.py", "services/orders/deep/x.py"]
    assert result.warnings == []


@pytest.mark.asyncio
async def test_several_components_in_one_repository_add_their_folders_together():
    source = FakeSource({"r1": {"api/a.py": text(), "web/b.js": text(), "docs/c.md": text()}})

    result = await gather(context([repo("r1")], [component("r1", "api"), component("r1", "web")]), source)

    assert sorted(paths(result)) == ["api/a.py", "web/b.js"]


@pytest.mark.asyncio
async def test_implementation_from_each_component_reaches_the_prompt_before_supporting_files():
    from app.recommendations import ProjectContext, SourceFile
    from app.recommendations.prompting import _render_files

    folders = ["backend/api", "backend/diagnosis", "backend/project", "backend/user", "frontend/web"]
    files = {}
    implementations = []
    for folder in folders:
        files.update({f"{folder}/README.md": text(90_000), f"{folder}/mvnw": text(15_000)})
        implementations.append(f"{folder}/src/main/handler.py")
        files[implementations[-1]] = "def handle():\n    return lookup()\n" * 500
        files.update({f"{folder}/tests/test_{i}.py": text(8_000) for i in range(12)})
    source = FakeSource({"r1": files})

    result = await gather(context([repo("r1")], [component("r1", folder) for folder in folders]), source)
    rendered, omitted, _ = _render_files(ProjectContext(
        goal="Find bottlenecks", repo_summary="", files=[SourceFile(**item) for item in result.files], components=[],
    ))

    assert set(paths(result)[:5]) == set(implementations)
    assert all(any(f"path: {path}\n" in block for block in rendered) for path in implementations)
    assert not set(implementations) & set(omitted)
    assert len(source.read_paths) == 40


@pytest.mark.asyncio
async def test_one_large_component_does_not_take_the_small_file_budget_from_another():
    source = FakeSource({"r1": {
        **{f"api/src/controller_{i:02}.java": text() for i in range(25)},
        "web/src/component.ts": text(),
    }})

    result = await gather(context([repo("r1")], [component("r1", "api"), component("r1", "web")]),
                          source, max_files=2)

    assert set(paths(result)) == {"api/src/controller_00.java", "web/src/component.ts"}


@pytest.mark.asyncio
async def test_runtime_handlers_beat_shallow_migrations_config_bootstrap_and_static_assets():
    folders = ["java", "python", "web"]
    source = FakeSource({"r1": {
        "java/src/main/resources/db/migration/V1__schema.sql": text(),
        "java/src/main/java/org/shop/config/SecurityConfig.java": text(),
        "java/src/main/java/org/shop/ShopApplication.java": text(),
        "java/src/main/java/org/shop/domain/Order.java": text(),
        "java/src/main/java/org/shop/orders/service/CreateOrderService.java": text(),
        "python/app/config.py": text(), "python/app/main.py": text(), "python/app/health.py": text(),
        "python/app/api/routes.py": text(),
        "web/src/index.html": text(), "web/src/main.ts": text(), "web/src/styles.scss": text(),
        "web/src/orders/store/orders.effects.ts": text(),
    }})

    result = await gather(context([repo("r1")], [component("r1", folder) for folder in folders]),
                          source, max_files=3)

    assert set(paths(result)) == {
        "java/src/main/java/org/shop/orders/service/CreateOrderService.java",
        "python/app/api/routes.py", "web/src/orders/store/orders.effects.ts",
    }


@pytest.mark.asyncio
async def test_provider_response_order_does_not_change_file_priority():
    class ReversedSource(FakeSource):
        async def read_files(self, *args):
            result = await super().read_files(*args)
            return FileContents(dict(reversed(list(result.files.items()))), result.skipped)

    source = ReversedSource({"r1": {"src/README.md": text(), "src/app.py": text()}})
    result = await gather(context([repo("r1")]), source)

    assert source.read_paths == ["src/app.py", "src/README.md"]
    assert paths(result) == ["src/app.py", "src/README.md"]


@pytest.mark.asyncio
async def test_supporting_files_remain_available_after_code_and_overlapping_folders_do_not_duplicate():
    source = FakeSource({"r1": {
        "src/.env": "SECRET=never-request",
        "src/tests/test_app.py": text(), "src/docs/guide.md": text(),
        "src/app/__init__.py": text(), "src/app/handler.py": text(), "src/README.md": text(),
    }})
    result = await gather(context([repo("r1")], [component("r1", "src"), component("r1", "src/app")]), source)

    assert paths(result)[0] == "src/app/handler.py"
    assert set(paths(result)) == set(source.repositories["r1"]) - {"src/.env"}
    assert len(source.read_paths) == len(set(source.read_paths))


@pytest.mark.asyncio
@pytest.mark.parametrize("spelling", ["src", "src/", "/src", "./src", "  src  "])
async def test_source_folders_are_read_however_they_are_spelled(spelling):
    source = FakeSource({"r1": {"src/a.py": text(), "other/b.py": text()}})

    result = await gather(context([repo("r1")], [component("r1", spelling)]), source)

    assert paths(result) == ["src/a.py"]


@pytest.mark.asyncio
async def test_a_folder_name_must_match_whole_names():
    source = FakeSource({"r1": {"src/a.py": text(), "src-old/b.py": text(), "srcs/c.py": text()}})

    result = await gather(context([repo("r1")]), source)

    assert paths(result) == ["src/a.py"]


@pytest.mark.asyncio
async def test_tests_and_docs_inside_a_source_folder_are_not_excluded():
    source = FakeSource({"r1": src("app.py", "tests/test_app.py", "docs/guide.md")})

    result = await gather(context([repo("r1")]), source)

    assert sorted(paths(result)) == ["src/app.py", "src/docs/guide.md", "src/tests/test_app.py"]


SETUP_FILES = {"README.md": "hello", "package.json": "{}", "pom.xml": "<project/>", "Dockerfile": "FROM x",
               "requirements.txt": "fastapi", "docker-compose.yml": "services: {}", "Makefile": "all:"}
NOT_SETUP = {"src/app.py": "code", "docs/README.md": "nested", "notes.txt": "x", "main.py": "root code"}
FALLBACK_WARNING = (
    'Only the project setup files of "app" were read because none of its components has a source folder. '
    "Set a source folder on a component to include its code."
)


@pytest.mark.asyncio
@pytest.mark.parametrize("source_path", ["", "   ", ".", "/", "./", None, "missing-key"])
async def test_without_a_real_source_folder_only_the_setup_files_are_read_and_a_warning_says_so(source_path):
    comp = {"id": "c", "name": "api", "repositoryId": "r1"}
    if source_path != "missing-key":
        comp["sourcePath"] = source_path
    source = FakeSource({"r1": {**SETUP_FILES, **NOT_SETUP}})

    result = await gather(context([repo("r1")], [comp]), source)

    assert sorted(source.read_paths) == sorted(SETUP_FILES)
    assert sorted(paths(result)) == sorted(SETUP_FILES)
    assert result.warnings == [FALLBACK_WARNING]


@pytest.mark.asyncio
async def test_a_repository_that_no_component_uses_also_gets_only_its_setup_files():
    source = FakeSource({"r1": {**SETUP_FILES, **NOT_SETUP}})

    result = await gather(context([repo("r1")], []), source)

    assert sorted(paths(result)) == sorted(SETUP_FILES)
    assert result.warnings == [FALLBACK_WARNING]


@pytest.mark.asyncio
async def test_the_setup_file_fallback_reads_at_most_ten_files():
    names = {f"requirements-{i:02}.txt": text() for i in range(15)}
    source = FakeSource({"r1": names})

    result = await gather(context([repo("r1")], []), source)

    assert len(source.read_paths) == 10 and len(result.files) == 10


@pytest.mark.asyncio
async def test_a_repository_without_setup_files_still_explains_itself():
    source = FakeSource({"r1": {"src/app.py": text()}})

    result = await gather(context([repo("r1")], []), source)

    assert result.files == []
    assert result.warnings == [FALLBACK_WARNING]


@pytest.mark.asyncio
async def test_never_asks_for_junk_empty_or_oversize_files():
    source = FakeSource(
        {"r1": {"src/ok.py": text(), "src/node_modules/x.js": text(), "src/logo.png": text(), "src/empty.py": "",
                "src/big.py": text()}},
        sizes={"src/big.py": MAX_FILE_BYTES + 1, "src/empty.py": 0},
    )

    result = await gather(context([repo("r1")]), source)

    assert source.read_paths == ["src/ok.py"]
    assert paths(result) == ["src/ok.py"]
    assert result.warnings == ['1 file in "app" was not read because it is over 100 KB.']


@pytest.mark.asyncio
async def test_never_asks_for_files_that_look_like_they_hold_credentials():
    secret_files = {"src/.env": "x", "src/.env.production": "x", "src/config/server.pem": "x",
                    "src/id_rsa": "x", "src/infra/prod.tfstate": "x", "src/credentials.json": "x"}
    source = FakeSource({"r1": {**secret_files, "src/.env.example": "A=1", "src/app.py": text()}})

    result = await gather(context([repo("r1")]), source)

    assert sorted(source.read_paths) == ["src/.env.example", "src/app.py"]
    assert sorted(paths(result)) == ["src/.env.example", "src/app.py"]


@pytest.mark.asyncio
async def test_says_so_when_a_large_file_inside_a_source_folder_was_not_read():
    source = FakeSource({"r1": {"src/ok.py": text(), "src/big.py": text(), "other/big.py": text()}},
                        sizes={"src/big.py": MAX_FILE_BYTES + 1, "other/big.py": MAX_FILE_BYTES + 1})

    result = await gather(context([repo("r1")], [component("r1", "src")]), source)

    assert result.warnings == ['1 file in "app" was not read because it is over 100 KB.']


@pytest.mark.asyncio
async def test_secrets_are_removed_from_what_is_returned_and_one_warning_counts_the_files():
    leaky = 'password = "hunter22x"\nprint("ok")\n'
    source = FakeSource({"r1": {"src/leaky.py": leaky, "src/also.py": 'token: "abc123def456"', "src/clean.py": "x = 1"}})

    result = await gather(context([repo("r1")]), source)

    by_path = {item["path"]: item["content"] for item in result.files}
    assert by_path["src/leaky.py"] == 'password = "[redacted]"\nprint("ok")\n'
    assert by_path["src/also.py"] == 'token: "[redacted]"'
    assert by_path["src/clean.py"] == "x = 1"
    assert result.warnings == ["Possible secrets were removed from 2 files before analysis."]


@pytest.mark.asyncio
async def test_a_file_with_one_secret_is_counted_in_the_singular():
    source = FakeSource({"r1": {"src/a.py": 'password = "hunter22x"'}})

    result = await gather(context([repo("r1")]), source)

    assert result.warnings == ["Possible secrets were removed from 1 file before analysis."]


@pytest.mark.asyncio
async def test_files_without_secrets_cause_no_warning():
    source = FakeSource({"r1": src("a.py", "b.py")})

    result = await gather(context([repo("r1")]), source)

    assert result.warnings == []


@pytest.mark.asyncio
async def test_reads_in_batches_of_twenty():
    source = FakeSource({"r1": {f"src/f{i:02}.py": text() for i in range(45)}})

    result = await gather(context([repo("r1")]), source, max_files=100)

    assert [len(batch) for _, batch in source.reads] == [20, 20, 5]
    assert len(result.files) == 45


# --- budgets ---


@pytest.mark.asyncio
async def test_the_file_cap_holds_across_batches_and_repositories():
    source = FakeSource({"a": {f"src/a{i:02}.py": text() for i in range(20)}, "b": {f"src/b{i:02}.py": text() for i in range(20)}})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source, max_files=25)

    assert len(source.read_paths) == 25
    assert len(result.files) == 25
    assert result.warnings == ["Stopped after 25 files; the analysis uses the files read so far."]


@pytest.mark.asyncio
async def test_only_the_first_repositories_are_read():
    source = FakeSource({str(i): {"src/a.py": text()} for i in range(5)})

    result = await gather(context([repo(str(i), f"r{i}") for i in range(5)]), source, max_repositories=3)

    assert source.listed == ["0", "1", "2"]
    assert result.warnings == ["Only the first 3 repositories were read."]


@pytest.mark.asyncio
async def test_repositories_that_components_use_are_read_first():
    source = FakeSource({"a": {"src/a.py": text()}, "b": {"src/b.py": text()}})

    await gather(context([repo("a", "one"), repo("b", "two")], [component("b", "src")]), source)

    assert source.listed == ["b", "a"]


@pytest.mark.asyncio
async def test_stops_when_the_time_is_up_and_keeps_what_was_read():
    class SlowSecond(FakeSource):
        async def list_files(self, project_id, repository_id, owner_id):
            if repository_id == "b":
                await asyncio.sleep(5)
            return await super().list_files(project_id, repository_id, owner_id)

    source = SlowSecond({"a": {"src/a.py": text()}, "b": {"src/b.py": text()}})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source, max_seconds=0.2)

    assert paths(result) == ["a/src/a.py"]
    assert result.warnings == ["Stopped reading repository files after 0.2 seconds; the analysis uses the 1 file read so far."]


@pytest.mark.asyncio
async def test_a_hung_source_cannot_hold_the_diagnosis_beyond_the_time_budget():
    source = FakeSource({"r1": {"src/a.py": text()}}, delay=5)

    result = await asyncio.wait_for(gather(context([repo("r1")]), source, max_seconds=0.1), timeout=2)

    assert result.files == []
    assert result.warnings == ["Stopped reading repository files after 0.1 seconds, so the analysis uses project details only."]


# --- several repositories ---


@pytest.mark.asyncio
async def test_paths_are_prefixed_with_the_repository_id_when_there_are_several():
    source = FakeSource({"id-a": {"src/README.md": "one"}, "id-b": {"src/README.md": "two"}})

    result = await gather(context([repo("id-a", "web"), repo("id-b", "api")]), source)

    assert result.files == [
        {"path": "id-a/src/README.md", "content": "one"},
        {"path": "id-b/src/README.md", "content": "two"},
    ]


@pytest.mark.asyncio
async def test_two_repositories_with_the_same_name_do_not_overwrite_each_other():
    source = FakeSource({"id-a": {"src/README.md": "one"}, "id-b": {"src/README.md": "two"}})

    result = await gather(context([repo("id-a", "app"), repo("id-b", "app")]), source)

    assert sorted(item["content"] for item in result.files) == ["one", "two"]
    assert len(set(paths(result))) == 2


@pytest.mark.asyncio
async def test_a_single_repository_keeps_plain_paths():
    source = FakeSource({"id-a": {"src/README.md": "one"}})

    result = await gather(context([repo("id-a", "app")]), source)

    assert paths(result) == ["src/README.md"]


# --- when things go wrong ---


@pytest.mark.asyncio
async def test_a_repository_without_a_working_credential_is_reported_and_the_next_one_is_still_read():
    source = FakeSource({"a": {"src/a.py": text()}, "b": {"src/b.py": text()}}, errors={("list", "a"): CREDENTIAL_UNAVAILABLE})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert paths(result) == ["b/src/b.py"]
    assert result.warnings == [
        'Files from "one" were not read because its connection needs to be set up again. '
        "Reconnect the repository and run a new diagnosis."
    ]


@pytest.mark.asyncio
async def test_a_repository_that_cannot_be_found_is_reported_and_the_next_one_is_still_read():
    source = FakeSource({"a": {"src/a.py": text()}, "b": {"src/b.py": text()}}, errors={("list", "a"): NOT_FOUND})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert paths(result) == ["b/src/b.py"]
    assert result.warnings == ['The repository "one" could not be found, so its files were not read.']


@pytest.mark.asyncio
@pytest.mark.parametrize("kind, message", [
    (PROVIDER_FAILED, 'Files from "one" could not be read because its hosting provider (GitHub or Bitbucket) '
                      "did not answer, so the analysis continues without them."),
    (NOT_READABLE, 'Files from "one" could not be read, so the analysis continues without them.'),
])
async def test_a_problem_with_one_repository_is_reported_and_the_next_one_is_still_read(kind, message):
    source = FakeSource({"a": {"src/a.py": text()}, "b": {"src/b.py": text()}}, errors={("list", "a"): kind})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert source.listed == ["a", "b"]
    assert paths(result) == ["b/src/b.py"]
    assert result.warnings == [message]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", [PROVIDER_FAILED, NOT_READABLE])
async def test_the_neutral_warnings_never_tell_the_user_to_reconnect(kind):
    source = FakeSource({"a": {"src/a.py": text()}}, errors={("list", "a"): kind})

    result = await gather(context([repo("a", "one")]), source)

    assert "reconnect" not in result.warnings[0].lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("kind, message", [
    (UNAVAILABLE, "Repository files could not be read right now because the service is unavailable, "
                  "so the analysis uses project details only."),
    (NOT_CONFIGURED, "Reading repository files is not set up on this server, so the analysis uses project details only."),
])
async def test_a_service_wide_problem_stops_everything_after_one_warning(kind, message):
    source = FakeSource({"a": {"src/a.py": text()}, "b": {"src/b.py": text()}}, errors={("list", "a"): kind})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert source.listed == ["a"]
    assert result.files == []
    assert result.warnings == [message]


@pytest.mark.asyncio
async def test_a_failure_while_reading_keeps_what_earlier_repositories_gave():
    source = FakeSource({"a": {"src/a.py": text()}, "b": {"src/b.py": text()}}, errors={("read", "b"): UNAVAILABLE})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert paths(result) == ["a/src/a.py"]
    assert len(result.warnings) == 1


@pytest.mark.asyncio
async def test_files_the_source_left_out_are_counted_in_one_warning():
    source = FakeSource({"r1": {"src/a.py": text(), "src/b.py": text(), "src/c.py": text()}}, skipped={"src/b.py": "binary", "src/c.py": "too_large"})

    result = await gather(context([repo("r1")]), source)

    assert paths(result) == ["src/a.py"]
    assert result.warnings == ["2 files could not be used (too large, not text, or missing)."]


@pytest.mark.asyncio
async def test_a_truncated_listing_is_mentioned():
    source = FakeSource({"r1": {"src/a.py": text()}}, truncated=["r1"])

    result = await gather(context([repo("r1")]), source)

    assert result.warnings == ['"app" has more files than could be listed, so some were not considered.']


@pytest.mark.asyncio
async def test_an_unexpected_error_never_escapes_and_earlier_files_are_kept():
    source = FakeSource({"a": {"src/a.py": text()}, "b": {"src/b.py": text()}}, errors={("list", "b"): RuntimeError("boom")})

    result = await gather(context([repo("a", "one"), repo("b", "two")]), source)

    assert paths(result) == ["a/src/a.py"]
    assert result.warnings == ["Repository files could not be read, so the analysis uses project details only."]


# --- nothing to read ---


@pytest.mark.asyncio
@pytest.mark.parametrize("ctx", [None, {}, "nope", {"repositories": "x"}, {"repositories": [], "components": []}])
async def test_a_project_with_no_usable_repository_gets_one_clear_warning(ctx):
    source = FakeSource({})

    result = await gather(ctx, source)

    assert result.files == []
    assert result.warnings == ["The project has no linked repository, so the analysis uses project details only."]
    # Only a context without a repositories key makes the gatherer ask the source for the list.
    listed_in_context = isinstance(ctx, dict) and "repositories" in ctx
    assert source.listed == ([] if listed_in_context else ["repositories"])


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


# --- which files were read (paths only, kept after the code is removed) ---


@pytest.mark.asyncio
async def test_it_reports_the_paths_of_the_files_it_returns_per_repository():
    source = FakeSource({"r1": src("a.py", "b.py")})

    result = await gather(context([repo("r1")]), source)

    assert result.files_read == [{"repositoryId": "r1", "paths": ["src/a.py", "src/b.py"]}]


@pytest.mark.asyncio
async def test_paths_are_the_repository_paths_even_when_the_returned_ones_carry_a_prefix():
    source = FakeSource({"id-a": src("a.py"), "id-b": src("b.py")})

    result = await gather(context([repo("id-a", "web"), repo("id-b", "api")]), source)

    assert paths(result) == ["id-a/src/a.py", "id-b/src/b.py"]
    assert result.files_read == [
        {"repositoryId": "id-a", "paths": ["src/a.py"]}, {"repositoryId": "id-b", "paths": ["src/b.py"]},
    ]


@pytest.mark.asyncio
async def test_files_that_were_dropped_are_not_reported_as_read():
    source = FakeSource({"r1": {"src/real.py": text(), "src/blank.py": "   \n"}})

    result = await gather(context([repo("r1")]), source)

    assert paths(result) == ["src/real.py"]
    assert result.files_read == [{"repositoryId": "r1", "paths": ["src/real.py"]}]


@pytest.mark.asyncio
async def test_nothing_read_means_nothing_reported():
    source = FakeSource({"r1": {}}, errors={("list", "r1"): NOT_FOUND})

    result = await gather(context([repo("r1")]), source)

    assert result.files == [] and result.files_read == []


# --- repositories listed by the source (Project Service's context no longer has them) ---


@pytest.mark.asyncio
async def test_without_repositories_in_the_context_the_source_lists_them():
    source = FakeSource({"a": src("app.py")}, linked=[repo("a", "shop")])

    result = await gather({"project": {"name": "shop"}, "components": [component("a")]}, source)

    assert paths(result) == ["src/app.py"]
    assert result.warnings == []
    assert source.listed == ["repositories", "a"]


@pytest.mark.asyncio
async def test_repositories_already_in_the_context_are_used_and_the_source_is_not_asked():
    source = FakeSource({"a": src("app.py")}, linked=[repo("other")])

    result = await gather(context([repo("a")]), source)

    assert paths(result) == ["src/app.py"]
    assert source.listed == ["a"]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind, warning", [
    (NOT_CONFIGURED, "Reading repository files is not set up on this server, so the analysis uses project details only."),
    (UNAVAILABLE, "Repository files could not be read right now because the service is unavailable, "
                  "so the analysis uses project details only."),
    (NOT_FOUND, LISTING_FAILED),
    (NOT_READABLE, LISTING_FAILED),
    (CREDENTIAL_UNAVAILABLE, LISTING_FAILED),
])
async def test_a_failed_repository_listing_is_one_warning_and_no_file_is_asked_for(kind, warning):
    source = FakeSource({}, errors={("repositories", None): kind})

    result = await gather({"components": []}, source)

    assert result.files == [] and result.warnings == [warning]
    assert source.listed == ["repositories"]


@pytest.mark.asyncio
async def test_a_repository_listing_that_outlasts_the_budget_stops_the_reading():
    source = FakeSource({"a": src("app.py")}, linked=[repo("a")], delay=0.5)

    result = await gather({"components": [component("a")]}, source, max_seconds=0.05)

    assert result.files == []
    assert result.warnings == [
        "Stopped reading repository files after 0.05 seconds, so the analysis uses project details only."
    ]


# --- the branch being benchmarked ---


@pytest.mark.asyncio
async def test_the_benchmarked_repository_is_read_at_the_benchmarked_branch_and_others_at_their_own():
    source = FakeSource({"r1": src("app.py"), "r2": src("web.py")})

    await gather_repository_files(context([repo("r1"), repo("r2")]), source, PROJECT, OWNER, FetchBudget(),
                                  refs={"r1": "develop"})

    assert ("list", "r1", "develop") in source.refs and ("read", "r1", "develop") in source.refs
    assert ("list", "r2", None) in source.refs and ("read", "r2", None) in source.refs
