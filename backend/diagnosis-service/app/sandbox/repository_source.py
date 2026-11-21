"""Download a repository archive from the Repository Integration Service, which holds the user's repository
credentials.

GET /internal/v1/projects/{projectId}/repositories/{repositoryId}/archive?ref=<ref> with X-User-Id and the shared
X-Internal-Secret (the same one the repository-file reads use) answers a .tar.gz. That endpoint is SCRUM-147's
work and does not exist yet; until it does, every download is refused and a diagnosis with a sandbox target fails
as sandbox_failed ("the repository could not be downloaded").

A refusal (4xx) is final; no answer or a 5xx may pass. The download is streamed and stopped at `max_bytes`.
The shared secret is never put in an error.
"""

from uuid import UUID

import httpx

from app.sandbox.archive import ArchiveLimits
from app.sandbox.errors import SourceNotFound, SourceUnavailable

DEFAULT_TIMEOUT_SECONDS = 60.0


class RepositoryServiceArchiveSource:
    def __init__(
        self,
        base_url: str,
        internal_secret: str | None,
        *,
        max_bytes: int = ArchiveLimits().max_compressed_bytes,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._secret = internal_secret.strip() if internal_secret and internal_secret.strip() else None
        self.max_bytes = max_bytes
        self.timeout = timeout
        self._transport = transport

    async def fetch_archive(self, project_id: UUID, repository_id: str, owner_id: UUID, ref: str | None) -> bytes:
        if self._secret is None:
            raise SourceNotFound("repository downloads are not configured (no internal secret)")
        url = f"{self.base_url}/internal/v1/projects/{project_id}/repositories/{repository_id}/archive"
        headers = {"X-User-Id": str(owner_id), "X-Internal-Secret": self._secret}
        params = {"ref": ref} if ref else None
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self._transport) as client:
                async with client.stream("GET", url, headers=headers, params=params) as response:
                    if response.status_code >= 500:
                        raise SourceUnavailable(f"the Repository Integration Service answered {response.status_code}")
                    if response.status_code != 200:
                        raise SourceNotFound(f"the Repository Integration Service refused the download ({response.status_code})")
                    data = bytearray()
                    async for chunk in response.aiter_bytes():
                        data += chunk
                        if len(data) > self.max_bytes:
                            raise SourceNotFound(f"the archive is larger than {self.max_bytes} bytes")
                    return bytes(data)
        except httpx.RequestError:
            raise SourceUnavailable("the Repository Integration Service could not be reached") from None
