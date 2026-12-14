"""HTTP client for the Repository Integration Service's internal repository endpoints.

The Repository Integration Service holds the users' GitHub and Bitbucket connections, so it is the
RepositoryFileSource the file gatherer reads through: it lists a project's linked repositories, lists a
repository's files and reads them. Every call sends X-User-Id (the service checks ownership with Project
Service) and the shared X-Internal-Secret; without a secret no call is made.
"""

from typing import Any, Optional

import httpx

from app.api.repository_file_gatherer import (
    CREDENTIAL_UNAVAILABLE,
    NOT_CONFIGURED,
    NOT_FOUND,
    NOT_READABLE,
    PROVIDER_FAILED,
    UNAVAILABLE,
    FileContents,
    FileListing,
    FileSourceError,
    ListedFile,
)

DEFAULT_REPOSITORY_SERVICE_URI = "http://repository-integration-service:8080"
# The service spends up to 20 seconds on a file call, so wait a little longer than that.
FILE_CALL_TIMEOUT = 25.0
INTERNAL_ACCESS_TITLE = "Internal access refused"


class RepositoryServiceClient:
    """Async client for the Repository Integration Service's /internal repository endpoints."""

    def __init__(self, base_url: str, internal_secret: Optional[str] = None, file_timeout: float = FILE_CALL_TIMEOUT):
        """
        Args:
            base_url: Repository Integration Service base URL (e.g., http://repository-integration-service:8080)
            internal_secret: Shared secret for its /internal endpoints; without one no call is made
            file_timeout: Request timeout in seconds for every call
        """
        self.base_url = base_url.rstrip("/")
        self._internal_secret = internal_secret.strip() if internal_secret and internal_secret.strip() else None
        self.file_timeout = file_timeout

    async def list_repositories(self, project_id: str, owner_id: str) -> list[dict]:
        """The repositories linked to the project, in the shape the gatherer reads (id, name, provider, ...).

        Raises:
            FileSourceError: with a kind that says what went wrong
        """
        body = await self._get_internal(f"/internal/v1/projects/{project_id}/repositories", owner_id)
        repositories = body.get("repositories")
        if not isinstance(repositories, list):
            raise FileSourceError(UNAVAILABLE)
        return [item for item in repositories if isinstance(item, dict) and isinstance(item.get("id"), str)]

    async def list_files(
        self, project_id: str, repository_id: str, owner_id: str, ref: Optional[str] = None
    ) -> FileListing:
        """List a linked repository's files (paths and sizes only), at `ref` or on its linked branch.

        Raises:
            FileSourceError: with a kind that says what went wrong
        """
        body = await self._get_internal(
            f"/internal/v1/projects/{project_id}/repositories/{repository_id}/files", owner_id,
            [("ref", ref)] if ref else None,
        )
        files = body.get("files")
        if not isinstance(files, list):
            raise FileSourceError(UNAVAILABLE)
        listed = [
            ListedFile(item["path"], item["size"])
            for item in files
            if isinstance(item, dict)
            and isinstance(item.get("path"), str)
            and isinstance(item.get("size"), int)
            and not isinstance(item.get("size"), bool)
        ]
        return FileListing(files=listed, truncated=body.get("truncated") is True)

    async def read_files(
        self, project_id: str, repository_id: str, owner_id: str, paths: list[str], ref: Optional[str] = None
    ) -> FileContents:
        """Read the text of the given files, at `ref` or on the linked branch, and learn why any were left out.

        Raises:
            FileSourceError: with a kind that says what went wrong
        """
        body = await self._get_internal(
            f"/internal/v1/projects/{project_id}/repositories/{repository_id}/files/content",
            owner_id,
            [("path", path) for path in paths] + ([("ref", ref)] if ref else []),
        )
        files, skipped = body.get("files"), body.get("skipped")
        if not isinstance(files, list) or not isinstance(skipped, list):
            raise FileSourceError(UNAVAILABLE)
        return FileContents(
            files={
                item["path"]: item["content"]
                for item in files
                if isinstance(item, dict) and isinstance(item.get("path"), str) and isinstance(item.get("content"), str)
            },
            skipped={
                item["path"]: str(item.get("reason", ""))
                for item in skipped
                if isinstance(item, dict) and isinstance(item.get("path"), str)
            },
        )

    async def _get_internal(
        self, path: str, owner_id: str, params: Optional[list[tuple[str, str]]] = None
    ) -> dict[str, Any]:
        """One GET to an /internal endpoint: no retry (the caller's time budget is shared) and every
        failure becomes a FileSourceError. The secret is never put in an error."""
        if self._internal_secret is None:
            raise FileSourceError(NOT_CONFIGURED)
        headers = {"X-User-Id": owner_id, "X-Internal-Secret": self._internal_secret}
        try:
            async with httpx.AsyncClient(timeout=self.file_timeout) as client:
                response = await client.get(f"{self.base_url}{path}", headers=headers, params=params)
        except httpx.RequestError:  # timeouts, refused connections, DNS
            raise FileSourceError(UNAVAILABLE) from None

        if response.status_code == 200:
            try:
                body = response.json()
            except ValueError:
                raise FileSourceError(UNAVAILABLE) from None
            if not isinstance(body, dict):
                raise FileSourceError(UNAVAILABLE)
            return body
        raise FileSourceError(self._file_error_kind(response))

    @staticmethod
    def _file_error_kind(response: "httpx.Response") -> str:
        status = response.status_code
        if status == 401:
            return NOT_CONFIGURED  # the shared secret is missing or wrong
        if status == 503:
            try:
                title = response.json().get("title")
            except (ValueError, AttributeError):
                title = None
            return NOT_CONFIGURED if title == INTERNAL_ACCESS_TITLE else UNAVAILABLE
        if status == 404:
            return NOT_FOUND
        if status == 409:
            return CREDENTIAL_UNAVAILABLE
        if status == 502:
            return PROVIDER_FAILED
        if 400 <= status < 500:
            return NOT_READABLE  # neutral: a 400 can mean a rejected token or an unreadable repository
        return UNAVAILABLE
