"""Downloading a repository archive from the Repository Integration Service's internal endpoint."""

import logging
from uuid import UUID

import httpx
import pytest

from app.sandbox.archive import ArchiveSnapshot
from app.sandbox.errors import (
    SourceCredentialsMissing, SourceNotFound, SourceRefNotFound, SourceTooLarge, SourceUnavailable,
)
from app.sandbox.repository_source import DEFAULT_TIMEOUT_SECONDS, RepositoryServiceArchiveSource

PROJECT = UUID("11111111-1111-4111-8111-111111111111")
OWNER = UUID("22222222-2222-4222-8222-222222222222")
REPO = "33333333-3333-4333-8333-333333333333"
SHARED = "shared-internal-value"
SHA = "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d"
ARCHIVE_HEADERS = {"X-Garage-Commit-Sha": SHA, "X-Garage-Resolved-Ref": "main", "X-Garage-Provider": "github"}


def source(handler, secret=SHARED, limit=1000) -> RepositoryServiceArchiveSource:
    return RepositoryServiceArchiveSource("http://repository-integration-service:8080/", secret, max_bytes=limit,
                                          transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_the_archive_is_downloaded_for_the_user_at_the_ref():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, content=b"\x1f\x8barchive", headers=ARCHIVE_HEADERS)

    snapshot = await source(handler).fetch_archive(PROJECT, REPO, OWNER, "main")

    assert snapshot.data == b"\x1f\x8barchive"
    request = seen[0]
    assert str(request.url) == (f"http://repository-integration-service:8080/internal/v1/projects/{PROJECT}"
                                f"/repositories/{REPO}/archive?ref=main")
    assert (request.headers["X-User-Id"], request.headers["X-Internal-Secret"]) == (str(OWNER), SHARED)


@pytest.mark.asyncio
async def test_the_snapshot_names_the_commit_the_ref_and_the_provider():
    snapshot = await source(lambda request: httpx.Response(200, content=b"x", headers=ARCHIVE_HEADERS)).fetch_archive(
        PROJECT, REPO, OWNER, "main")

    assert snapshot == ArchiveSnapshot(b"x", SHA, "main", "github")


@pytest.mark.asyncio
async def test_the_default_branch_the_service_chose_is_reported_when_no_ref_was_asked_for():
    headers = {**ARCHIVE_HEADERS, "X-Garage-Resolved-Ref": "develop"}

    snapshot = await source(lambda request: httpx.Response(200, content=b"x", headers=headers)).fetch_archive(
        PROJECT, REPO, OWNER, None)

    assert snapshot.resolved_ref == "develop"


@pytest.mark.asyncio
async def test_without_a_ref_the_default_branch_is_asked_for():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, content=b"x", headers=ARCHIVE_HEADERS)

    await source(handler).fetch_archive(PROJECT, REPO, OWNER, None)

    assert seen[0].url.query == b""


@pytest.mark.asyncio
async def test_an_older_service_that_names_no_commit_still_downloads(caplog):
    with caplog.at_level(logging.WARNING):
        snapshot = await source(lambda request: httpx.Response(200, content=b"x")).fetch_archive(
            PROJECT, REPO, OWNER, "main")

    assert snapshot == ArchiveSnapshot(b"x", None, "main", None)
    assert "X-Garage-Commit-Sha" in caplog.text


@pytest.mark.parametrize("value", ["abc", SHA.upper(), SHA + "0", "not a commit", ""])
@pytest.mark.asyncio
async def test_a_commit_that_is_not_a_full_lowercase_id_is_not_recorded(value):
    headers = {**ARCHIVE_HEADERS, "X-Garage-Commit-Sha": value}

    snapshot = await source(lambda request: httpx.Response(200, content=b"x", headers=headers)).fetch_archive(
        PROJECT, REPO, OWNER, "main")

    assert snapshot.commit_sha is None


@pytest.mark.asyncio
async def test_a_provider_it_does_not_know_is_not_recorded():
    headers = {**ARCHIVE_HEADERS, "X-Garage-Provider": "gitlab"}

    snapshot = await source(lambda request: httpx.Response(200, content=b"x", headers=headers)).fetch_archive(
        PROJECT, REPO, OWNER, "main")

    assert snapshot.provider is None


@pytest.mark.asyncio
async def test_a_connection_that_must_be_renewed_is_told_apart():
    with pytest.raises(SourceCredentialsMissing):
        await source(lambda request: httpx.Response(409)).fetch_archive(PROJECT, REPO, OWNER, "main")


@pytest.mark.asyncio
async def test_a_repository_or_ref_that_is_not_there_is_told_apart():
    with pytest.raises(SourceRefNotFound):
        await source(lambda request: httpx.Response(404)).fetch_archive(PROJECT, REPO, OWNER, "main")


@pytest.mark.asyncio
async def test_an_archive_the_service_calls_too_large_is_told_apart():
    with pytest.raises(SourceTooLarge):
        await source(lambda request: httpx.Response(413)).fetch_archive(PROJECT, REPO, OWNER, "main")


@pytest.mark.parametrize("status", [400, 401, 403, 422])
@pytest.mark.asyncio
async def test_any_other_refusal_is_final_but_not_one_of_the_three(status):
    with pytest.raises(SourceNotFound) as raised:
        await source(lambda request: httpx.Response(status)).fetch_archive(PROJECT, REPO, OWNER, "main")

    assert not isinstance(raised.value, (SourceCredentialsMissing, SourceRefNotFound, SourceTooLarge))


@pytest.mark.parametrize("status", [500, 502, 503, 504])
@pytest.mark.asyncio
async def test_a_server_error_may_pass(status):
    with pytest.raises(SourceUnavailable):
        await source(lambda request: httpx.Response(status)).fetch_archive(PROJECT, REPO, OWNER, "main")


@pytest.mark.asyncio
async def test_an_unreachable_repository_service_may_pass():
    def handler(request):
        raise httpx.ConnectError("refused")

    with pytest.raises(SourceUnavailable):
        await source(handler).fetch_archive(PROJECT, REPO, OWNER, "main")


@pytest.mark.asyncio
async def test_a_wait_that_runs_out_may_pass():
    def handler(request):
        raise httpx.ReadTimeout("too slow")

    with pytest.raises(SourceUnavailable):
        await source(handler).fetch_archive(PROJECT, REPO, OWNER, "main")


@pytest.mark.asyncio
async def test_an_archive_over_the_limit_is_refused_while_downloading():
    with pytest.raises(SourceTooLarge, match="larger than 1000 bytes"):
        await source(lambda request: httpx.Response(200, content=b"x" * 1001)).fetch_archive(PROJECT, REPO, OWNER, None)


@pytest.mark.asyncio
async def test_an_archive_that_declares_itself_too_large_is_refused_before_it_is_read():
    class Unread(httpx.AsyncByteStream):
        read = False

        async def __aiter__(self):
            Unread.read = True
            yield b"x"

    def handler(request):
        return httpx.Response(200, headers={"Content-Length": "5000"}, stream=Unread())

    with pytest.raises(SourceTooLarge):
        await source(handler).fetch_archive(PROJECT, REPO, OWNER, None)

    assert Unread.read is False


@pytest.mark.asyncio
async def test_the_wait_for_a_slow_first_byte_is_long_enough_for_a_cold_start_and_a_provider_download():
    assert DEFAULT_TIMEOUT_SECONDS >= 150
    assert RepositoryServiceArchiveSource("http://x", SHARED).timeout == DEFAULT_TIMEOUT_SECONDS


@pytest.mark.asyncio
async def test_without_the_shared_secret_nothing_is_sent():
    calls = []

    with pytest.raises(SourceNotFound, match="not configured"):
        await source(lambda request: calls.append(request), secret=None).fetch_archive(PROJECT, REPO, OWNER, None)

    assert calls == []


@pytest.mark.parametrize("status", [400, 403, 409, 404, 413, 500])
@pytest.mark.asyncio
async def test_the_shared_secret_never_appears_in_an_error(status):
    with pytest.raises((SourceNotFound, SourceUnavailable)) as raised:
        await source(lambda request: httpx.Response(status, text=SHARED)).fetch_archive(PROJECT, REPO, OWNER, None)

    assert SHARED not in str(raised.value)
