"""HTTP client for Project Service calls: a project, and its context, for the user who owns it.

Repository files are not read here: they come from the Repository Integration Service (see
app/api/repository_service.py).
"""

import httpx
from typing import Optional, Dict, Any


class ServiceUnavailableException(Exception):
    """Project Service is unavailable (timeout or 503)."""
    pass


class ProjectServiceClient:
    """Async HTTP client for Project Service integration.

    Calls Project Service with the trusted X-User-Id header to verify
    project ownership before processing diagnosis requests.
    """

    def __init__(self, base_url: str, timeout: float = 5.0):
        """
        Args:
            base_url: Project Service base URL (e.g., http://project-service:8080)
            timeout: Request timeout in seconds (default 5)
        """
        self.base_url = base_url
        self.timeout = timeout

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
