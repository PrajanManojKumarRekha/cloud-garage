"""The sandbox worker's results receiver: where a harness on this machine reports its runs.

The harness cannot reach the diagnosis service, so it POSTs here with the same path and bearer token it would
use there. The report is stored, with the token, for the diagnosis side to collect and hand to its own results
endpoint, which checks the token and the runs. Nothing is checked here beyond the presence of a token and the size.
"""

from uuid import UUID

from fastapi import FastAPI, Header, Request, Response
from fastapi.responses import JSONResponse

from app.sandbox.remote.transport import SandboxTransport

MAX_BODY_BYTES = 1024 * 1024


def _problem(status: int, title: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"status": status, "title": title},
                        media_type="application/problem+json")


def _bearer(header: str | None) -> str | None:
    scheme, _, token = (header or "").partition(" ")
    return token.strip() or None if scheme.lower() == "bearer" else None


async def _read(request: Request) -> bytes | None:
    """The body, or None once it passes MAX_BODY_BYTES (checked while reading, not only from Content-Length)."""
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > MAX_BODY_BYTES:
        return None
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY_BYTES:
            return None
    return bytes(body)


def create_app(transport: SandboxTransport) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.post("/internal/v1/sandbox-executions/{execution_id}/results", status_code=202)
    async def receive_results(execution_id: UUID, request: Request, authorization: str | None = Header(None)):
        """202 once the report is stored; 401 without a bearer token; 413 over 1 MB."""
        token = _bearer(authorization)
        if token is None:
            return _problem(401, "A bearer token is required")
        body = await _read(request)
        if body is None:
            return _problem(413, f"The report is larger than {MAX_BODY_BYTES} bytes")
        await transport.put_results(str(execution_id), body, token)
        return Response(status_code=202)

    return app
