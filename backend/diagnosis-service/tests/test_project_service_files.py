from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.api.dependencies import get_project_service
from app.api.project_service import ProjectServiceClient
from app.api.repository_file_gatherer import (
    CREDENTIAL_UNAVAILABLE,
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

BASE = "http://project-service:8080"
PROJECT = "22222222-2222-2222-2222-222222222222"
REPOSITORY = "33333333-3333-3333-3333-333333333333"
OWNER = "11111111-1111-1111-1111-111111111111"
SECRET = "s3cret-value"
LIST_URL = f"{BASE}/internal/v1/projects/{PROJECT}/repositories/{REPOSITORY}/files"
READ_URL = f"{LIST_URL}/content"


def client(secret=SECRET):
    return ProjectServiceClient(base_url=BASE, internal_secret=secret)


def reply(status, body=None, raw=None, url=LIST_URL):
    request = httpx.Request("GET", url)
    if raw is not None:
        return httpx.Response(status, content=raw, request=request)
    return httpx.Response(status, json=body if body is not None else {}, request=request)


def patched_get(response=None, side_effect=None):
    mock = AsyncMock(return_value=response, side_effect=side_effect)
    return patch("httpx.AsyncClient.get", new=mock), mock


async def error_kind(response=None, side_effect=None, read=False):
    context, _ = patched_get(response, side_effect)
    with context:
        with pytest.raises(FileSourceError) as raised:
            if read:
                await client().read_files(PROJECT, REPOSITORY, OWNER, ["a.py"])
            else:
                await client().list_files(PROJECT, REPOSITORY, OWNER)
    return raised.value.kind


# --- listing ---


@pytest.mark.asyncio
async def test_list_files_calls_the_internal_endpoint_with_both_headers():
    body = {"ref": "main", "truncated": True, "files": [{"path": "src/app.py", "size": 120}]}
    context, mock = patched_get(reply(200, body))

    with context:
        listing = await client().list_files(PROJECT, REPOSITORY, OWNER)

    assert listing == FileListing([ListedFile("src/app.py", 120)], truncated=True)
    mock.assert_awaited_once()
    assert mock.await_args.args == (LIST_URL,)
    assert mock.await_args.kwargs["headers"] == {"X-User-Id": OWNER, "X-Internal-Secret": SECRET}


@pytest.mark.asyncio
async def test_list_files_ignores_malformed_entries():
    body = {"files": [{"path": "ok.py", "size": 1}, {"path": 3, "size": 1}, {"path": "x.py"}, "nope",
                      {"path": "b.py", "size": True}]}
    context, _ = patched_get(reply(200, body))

    with context:
        listing = await client().list_files(PROJECT, REPOSITORY, OWNER)

    assert listing.files == [ListedFile("ok.py", 1)]
    assert listing.truncated is False


# --- reading ---


@pytest.mark.asyncio
async def test_read_files_sends_each_path_as_its_own_parameter():
    body = {"files": [{"path": "a.py", "content": "print()"}], "skipped": [{"path": "b,c.md", "reason": "binary"}]}
    context, mock = patched_get(reply(200, body, url=READ_URL))

    with context:
        contents = await client().read_files(PROJECT, REPOSITORY, OWNER, ["a.py", "b,c.md"])

    assert contents == FileContents(files={"a.py": "print()"}, skipped={"b,c.md": "binary"})
    assert mock.await_args.args == (READ_URL,)
    assert mock.await_args.kwargs["params"] == [("path", "a.py"), ("path", "b,c.md")]
    assert mock.await_args.kwargs["headers"]["X-Internal-Secret"] == SECRET


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [{}, {"files": []}, {"skipped": []}, {"files": "x", "skipped": []}])
async def test_read_files_with_an_unexpected_body_is_unavailable(body):
    assert await error_kind(reply(200, body, url=READ_URL), read=True) == UNAVAILABLE


# --- the shared secret ---


@pytest.mark.asyncio
@pytest.mark.parametrize("secret", [None, "", "   "])
async def test_without_a_secret_no_request_is_made(secret):
    context, mock = patched_get(reply(200, {"files": []}))

    with context:
        with pytest.raises(FileSourceError) as raised:
            await client(secret).list_files(PROJECT, REPOSITORY, OWNER)

    assert raised.value.kind == NOT_CONFIGURED
    mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_the_secret_never_appears_in_an_error():
    for failure in (httpx.ConnectError(f"cannot reach {SECRET}"), httpx.ReadTimeout(f"slow {SECRET}")):
        context, _ = patched_get(side_effect=failure)
        with context:
            with pytest.raises(FileSourceError) as raised:
                await client().list_files(PROJECT, REPOSITORY, OWNER)
        assert SECRET not in str(raised.value) and SECRET not in repr(raised.value)
        assert raised.value.__cause__ is None and raised.value.__suppress_context__


def test_get_project_service_passes_the_secret_from_the_environment(monkeypatch):
    import asyncio

    monkeypatch.setenv("INTERNAL_API_SECRET", f"  {SECRET}  ")
    monkeypatch.setenv("PROJECT_SERVICE_URI", BASE)
    built = asyncio.run(get_project_service())
    assert built._internal_secret == SECRET

    monkeypatch.delenv("INTERNAL_API_SECRET")
    assert asyncio.run(get_project_service())._internal_secret is None


# --- what each answer means ---


@pytest.mark.asyncio
@pytest.mark.parametrize("response, kind", [
    (reply(401, {"title": "Internal access refused"}), NOT_CONFIGURED),
    (reply(503, {"title": "Internal access refused"}), NOT_CONFIGURED),
    (reply(503, {"title": "Service Unavailable"}), UNAVAILABLE),
    (reply(503, {}), UNAVAILABLE),
    (reply(503, raw=b"<html>down</html>"), UNAVAILABLE),
    (reply(404, {"title": "Repository not found"}), NOT_FOUND),
    (reply(409, {"title": "Repository credential unavailable"}), CREDENTIAL_UNAVAILABLE),
    (reply(400, {"title": "Invalid request"}), NOT_READABLE),
    (reply(403, {}), NOT_READABLE),
    (reply(502, {"title": "Bad Gateway"}), PROVIDER_FAILED),
    (reply(500, {}), UNAVAILABLE),
    (reply(504, {}), UNAVAILABLE),
])
async def test_each_error_status_means_one_outcome(response, kind):
    assert await error_kind(response) == kind
    assert await error_kind(response, read=True) == kind


@pytest.mark.asyncio
@pytest.mark.parametrize("response", [reply(200, raw=b"not json"), reply(200, raw=b"[1, 2]"), reply(200, raw=b'"text"')])
async def test_a_success_that_is_not_a_json_object_is_unavailable(response):
    assert await error_kind(response) == UNAVAILABLE


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [
    httpx.ReadTimeout("slow"), httpx.ConnectTimeout("slow"), httpx.ConnectError("refused"), httpx.RemoteProtocolError("bad"),
])
async def test_network_failures_are_unavailable_and_are_not_retried(failure):
    context, mock = patched_get(side_effect=failure)

    with context:
        with pytest.raises(FileSourceError) as raised:
            await client().list_files(PROJECT, REPOSITORY, OWNER)

    assert raised.value.kind == UNAVAILABLE
    assert mock.await_count == 1


@pytest.mark.asyncio
async def test_file_calls_use_the_file_timeout_not_the_short_one():
    seen = {}
    original = httpx.AsyncClient.__init__

    def spy(self, *args, **kwargs):
        seen["timeout"] = kwargs.get("timeout")
        original(self, *args, **kwargs)

    context, _ = patched_get(reply(200, {"files": []}))
    with context, patch.object(httpx.AsyncClient, "__init__", spy):
        await client().list_files(PROJECT, REPOSITORY, OWNER)

    assert seen["timeout"] == 25.0


# --- the client works as the gatherer's file source ---


@pytest.mark.asyncio
async def test_the_gatherer_reads_files_through_the_client():
    repo_context = {
        "repositories": [{"id": REPOSITORY, "name": "shop", "provider": "github"}],
        "components": [{"id": "c1", "name": "api", "repositoryId": REPOSITORY, "sourcePath": "src"}],
    }

    async def fake_get(url, headers=None, params=None):
        if url == LIST_URL:
            return reply(200, {"files": [{"path": "README.md", "size": 5}, {"path": "src/app.py", "size": 9}]})
        wanted = [value for _, value in params]
        return reply(200, {"files": [{"path": p, "content": f"text of {p}"} for p in wanted], "skipped": []}, url=url)

    context, mock = patched_get(side_effect=fake_get)
    with context:
        result = await gather_repository_files(repo_context, client(), PROJECT, OWNER, FetchBudget())

    assert result.files == [{"path": "src/app.py", "content": "text of src/app.py"}]
    assert result.warnings == []
    assert mock.await_count == 2
    assert mock.await_args.kwargs["params"] == [("path", "src/app.py")]  # README.md is outside the source folder


@pytest.mark.asyncio
async def test_the_gatherer_turns_a_409_into_a_reconnect_warning_and_keeps_going():
    repo_context = {"repositories": [{"id": REPOSITORY, "name": "shop", "provider": "github"}], "components": []}
    context, _ = patched_get(reply(409, {"title": "Repository credential unavailable"}))

    with context:
        result = await gather_repository_files(repo_context, client(), PROJECT, OWNER, FetchBudget())

    assert result.files == []
    assert "Reconnect the repository" in result.warnings[0]
