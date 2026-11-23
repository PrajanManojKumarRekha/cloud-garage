"""Download a repository archive from the Repository Integration Service, which holds the user's repository
credentials.

GET /internal/v1/projects/{projectId}/repositories/{repositoryId}/archive?ref=<ref> with X-User-Id and the shared
X-Internal-Secret (the same one the repository-file reads use) answers a .tar.gz of one exact commit, and says which
in X-Garage-Commit-Sha, X-Garage-Resolved-Ref and X-Garage-Provider.

What a refusal means is told apart by its status, so the user can be told what to do:
  409 the user's connection to GitHub or Bitbucket must be renewed   -> SourceCredentialsMissing (final)
  404 the repository, branch, tag or commit was not found           -> SourceRefNotFound (final)
  413 the archive is larger than the limit                           -> SourceTooLarge (final)
  any other 4xx                                                      -> SourceNotFound (final)
  no answer, or a 5xx                                                -> SourceUnavailable (the job retries)

The download is streamed and stopped at `max_bytes`. The shared secret is never put in an error.
"""

import logging
import re
from uuid import UUID

import httpx

from app.sandbox.archive import ArchiveLimits, ArchiveSnapshot
from app.sandbox.errors import (
    SourceCredentialsMissing, SourceNotFound, SourceRefNotFound, SourceTooLarge, SourceUnavailable,
)

logger = logging.getLogger(__name__)

# The Repository Integration Service stores the whole archive before it sends the first byte, so the wait for it
# covers a cold start of its scaled-to-zero app (about 40 s), the owner check, the ref lookup and the provider's
# download (up to about 75 s). 180 s stays under Azure's 240 s ingress limit.
DEFAULT_TIMEOUT_SECONDS = 180.0
CONNECT_TIMEOUT_SECONDS = 15.0

COMMIT_SHA_HEADER = "X-Garage-Commit-Sha"
RESOLVED_REF_HEADER = "X-Garage-Resolved-Ref"
PROVIDER_HEADER = "X-Garage-Provider"
COMMIT_SHA = re.compile(r"[0-9a-f]{40}")
PROVIDERS = ("github", "bitbucket")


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

    async def fetch_archive(self, project_id: UUID, repository_id: str, owner_id: UUID,
                            ref: str | None) -> ArchiveSnapshot:
        if self._secret is None:
            raise SourceNotFound("repository downloads are not configured (no internal secret)")
        url = f"{self.base_url}/internal/v1/projects/{project_id}/repositories/{repository_id}/archive"
        headers = {"X-User-Id": str(owner_id), "X-Internal-Secret": self._secret}
        params = {"ref": ref} if ref else None
        timeout = httpx.Timeout(self.timeout, connect=CONNECT_TIMEOUT_SECONDS)
        try:
            async with httpx.AsyncClient(timeout=timeout, transport=self._transport) as client:
                async with client.stream("GET", url, headers=headers, params=params) as response:
                    self._check_status(response)
                    data = bytearray()
                    async for chunk in response.aiter_bytes():
                        data += chunk
                        if len(data) > self.max_bytes:
                            raise SourceTooLarge(f"the archive is larger than {self.max_bytes} bytes")
                    return self._snapshot(bytes(data), response.headers, ref)
        except httpx.RequestError:
            raise SourceUnavailable("the Repository Integration Service could not be reached") from None

    def _check_status(self, response: httpx.Response) -> None:
        status = response.status_code
        if status >= 500:
            raise SourceUnavailable(f"the Repository Integration Service answered {status}")
        if status == 409:
            raise SourceCredentialsMissing("the connection to the repository's provider must be renewed")
        if status == 404:
            raise SourceRefNotFound("the repository, branch, tag or commit was not found")
        if status == 413:
            raise SourceTooLarge(f"the archive is larger than {self.max_bytes} bytes")
        if status != 200:
            raise SourceNotFound(f"the Repository Integration Service refused the download ({status})")
        declared = response.headers.get("content-length", "")
        if declared.isdigit() and int(declared) > self.max_bytes:
            raise SourceTooLarge(f"the archive is larger than {self.max_bytes} bytes")

    @staticmethod
    def _snapshot(data: bytes, headers: httpx.Headers, requested_ref: str | None) -> ArchiveSnapshot:
        commit = headers.get(COMMIT_SHA_HEADER, "").strip()
        provider = headers.get(PROVIDER_HEADER, "").strip().lower()
        if not COMMIT_SHA.fullmatch(commit):
            # An older Repository Integration Service does not name the commit. The benchmark can still run.
            logger.warning("The repository archive came without a valid %s header", COMMIT_SHA_HEADER)
            commit = ""
        return ArchiveSnapshot(
            data=data,
            commit_sha=commit or None,
            resolved_ref=headers.get(RESOLVED_REF_HEADER, "").strip() or requested_ref,
            provider=provider if provider in PROVIDERS else None,
        )
