"""Extract and validate the trusted X-User-Id header from the gateway."""

from fastapi import Header, HTTPException
from uuid import UUID


async def current_owner(x_user_id: str = Header(None)) -> str:
    """
    Extract and validate X-User-Id header as Garage UUID.

    The gateway (ResolveUserIdentity filter) has already:
    - Validated the JWT
    - Resolved Auth0 subject to Garage UUID
    - Attached this header

    This dependency validates the header is present and a valid UUID format.

    Args:
        x_user_id: X-User-Id header value

    Returns:
        Validated owner UUID string

    Raises:
        HTTPException: 401 if missing or invalid format
    """
    if not x_user_id:
        raise HTTPException(
            status_code=401,
            detail="Missing X-User-Id header"
        )

    try:
        # Validate it's a valid UUID
        UUID(x_user_id)
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid X-User-Id format (must be UUID)"
        )

    return x_user_id
