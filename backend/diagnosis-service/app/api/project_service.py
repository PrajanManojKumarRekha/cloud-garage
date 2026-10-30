"""HTTP client for internal Project Service calls."""

import httpx
from typing import Optional, Dict, Any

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

# Project Service spends up to 20 seconds on a file call, so wait a little longer than that.
FILE_CALL_TIMEOUT = 25.0
INTERNAL_ACCESS_TITLE = "Internal access refused"


class ServiceUnavailableException(Exception):
    """Project Service is unavailable (timeout or 503)."""
    pass


class ProjectServiceClient:
    """Async HTTP client for Project Service integration.

    Calls Project Service with the trusted X-User-Id header to verify
    project ownership before processing diagnosis requests. It is also the
    RepositoryFileSource the file gatherer reads through (see list_files and read_files).
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = 5.0,
        internal_secret: Optional[str] = None,
        file_timeout: float = FILE_CALL_TIMEOUT,
    ):
        """
        Args:
            base_url: Project Service base URL (e.g., http://project-service:8080)
            timeout: Request timeout in seconds (default 5)
            internal_secret: Shared secret for Project Service /internal endpoints; without one
                the file calls are not attempted
            file_timeout: Request timeout in seconds for file calls
        """
        self.base_url = base_url
        self.timeout = timeout
        self._internal_secret = internal_secret.strip() if internal_secret and internal_secret.strip() else None
        self.file_timeout = file_timeout

    async def get_project(self, project_id: str, owner_id: str) -> Optional[Dict[str, Any]]:
        """
        Get project by ID with ownership verification.

        Makes an async HTTP GET request to Project Service with the trusted
        X-User-Id header. Project Service filters by project ID, owner UUID,
        and not-deleted status.

        Args:
            project_id: Project ID (UUID)
            owner_id: Owner UUID (from X-User-Id header)

        Returns:
            Project dict if found and user owns it
            None if 404 (user doesn't own it or project doesn't exist)

        Raises:
            ServiceUnavailableException: On timeout, 503, or other 5xx errors
        """
        return await self._get(f"/api/v1/projects/{project_id}", owner_id)

    async def get_project_context(self, project_id: str, owner_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the project's aggregate context (project, repositories, components, relationships,
        database tables) with the same ownership rules and error behaviour as get_project.

        Returns:
            Context dict if found and user owns it
            None if 404 (user doesn't own it or project doesn't exist)

        Raises:
            ServiceUnavailableException: On timeout, 503, or other 5xx errors
        """
        return await self._get(f"/api/v1/projects/{project_id}/context", owner_id)

    async def _get(self, path: str, owner_id: str) -> Optional[Dict[str, Any]]:
        url = f"{self.base_url}{path}"
        headers = {"X-User-Id": owner_id}

        # Retry once on connection error, then raise
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(url, headers=headers)

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 404:
                    return None
                elif response.status_code == 503:
                    raise ServiceUnavailableException("Project Service unavailable")
                else:
                    # Other 5xx errors
                    raise ServiceUnavailableException(
                        f"Project Service error: {response.status_code}"
                    )

            except httpx.TimeoutException:
                if attempt == 1:  # Last retry
                    raise ServiceUnavailableException("Project Service request timeout")
                # Retry once
                continue

            except httpx.ConnectError:
                if attempt == 1:  # Last retry
                    raise ServiceUnavailableException("Could not connect to Project Service")
                # Retry once
                continue

            except httpx.RequestError as e:
                # Other httpx errors (DNS, etc.)
                if attempt == 1:
                    raise ServiceUnavailableException(f"Project Service unavailable: {str(e)}")
                continue

        # Should not reach here, but safeguard
        raise ServiceUnavailableException("Project Service unavailable")

    async def list_files(self, project_id: str, repository_id: str, owner_id: str) -> FileListing:
        """List a linked repository's files (paths and sizes only).

        Raises:
            FileSourceError: with a kind that says what went wrong
        """
        body = await self._get_internal(
            f"/internal/v1/projects/{project_id}/repositories/{repository_id}/files", owner_id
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
        self, project_id: str, repository_id: str, owner_id: str, paths: list[str]
    ) -> FileContents:
        """Read the text of the given files, and learn why any were left out.

        Raises:
            FileSourceError: with a kind that says what went wrong
        """
        body = await self._get_internal(
            f"/internal/v1/projects/{project_id}/repositories/{repository_id}/files/content",
            owner_id,
            [("path", path) for path in paths],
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
    ) -> Dict[str, Any]:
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
