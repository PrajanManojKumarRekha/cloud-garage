"""Downloading a repository archive from the Repository Integration Service's internal endpoint."""

from uuid import UUID

import httpx
import pytest

from app.sandbox.errors import SourceNotFound, SourceUnavailable
from app.sandbox.repository_source import RepositoryServiceArchiveSource

PROJECT = UUID("11111111-1111-4111-8111-111111111111")
OWNER = UUID("22222222-2222-4222-8222-222222222222")
REPO = "33333333-3333-4333-8333-333333333333"
SHARED = "shared-internal-value"


def source(handler, secret=SHARED, limit=1000) -> RepositoryServiceArchiveSource:
    return RepositoryServiceArchiveSource("http://repository-integration-service:8080/", secret, max_bytes=limit,
                                          transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_the_archive_is_downloaded_for_the_user_at_the_ref():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, content=b"\x1f\x8barchive")

    data = await source(handler).fetch_archive(PROJECT, REPO, OWNER, "main")

    assert data == b"\x1f\x8barchive"
    request = seen[0]
    assert str(request.url) == (f"http://repository-integration-service:8080/internal/v1/projects/{PROJECT}"
                                f"/repositories/{REPO}/archive?ref=main")
    assert (request.headers["X-User-Id"], request.headers["X-Internal-Secret"]) == (str(OWNER), SHARED)


@pytest.mark.asyncio
async def test_without_a_ref_the_default_branch_is_asked_for():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, content=b"x")

    await source(handler).fetch_archive(PROJECT, REPO, OWNER, None)

    assert seen[0].url.query == b""


@pytest.mark.parametrize("status", [400, 401, 403, 404, 413, 422])
@pytest.mark.asyncio
async def test_a_refusal_is_final(status):
    with pytest.raises(SourceNotFound):
        await source(lambda request: httpx.Response(status)).fetch_archive(PROJECT, REPO, OWNER, "main")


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
async def test_an_archive_over_the_limit_is_refused_while_downloading():
    with pytest.raises(SourceNotFound, match="larger than 1000 bytes"):
        await source(lambda request: httpx.Response(200, content=b"x" * 1001)).fetch_archive(PROJECT, REPO, OWNER, None)


@pytest.mark.asyncio
async def test_without_the_shared_secret_nothing_is_sent():
    calls = []

    with pytest.raises(SourceNotFound, match="not configured"):
        await source(lambda request: calls.append(request), secret=None).fetch_archive(PROJECT, REPO, OWNER, None)

    assert calls == []


@pytest.mark.asyncio
async def test_the_shared_secret_never_appears_in_an_error():
    with pytest.raises(SourceNotFound) as raised:
        await source(lambda request: httpx.Response(403, text=SHARED)).fetch_archive(PROJECT, REPO, OWNER, None)

    assert SHARED not in str(raised.value)
