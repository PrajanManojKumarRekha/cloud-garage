"""The sandbox worker's results receiver: where a harness on this machine reports its runs.

The harness cannot reach the diagnosis service, so it POSTs here with the same path and bearer token it would
use there. The report is stored, with the token, for the diagnosis side to collect and hand to its own results
endpoint, which checks the token and the runs. Nothing is checked here beyond the presence of a token and the size.
"""

from uuid import UUID

from fastapi import FastAPI, Header, Request, Response
from fastapi.responses import JSONResponse

from app.sandbox.remote.transport import SandboxTransport

# A report holds one result per run (5 at most), each about 430 bytes, or up to 2,000 characters of error message:
# 1.3 KB measured, about 12.5 KB at the contract's worst. The limit is about 10 times that worst case.
MAX_BODY_BYTES = 128 * 1024


def _problem(status: int, title: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"status": status, "title": title},
                        media_type="application/problem+json")


def _bearer(header: str | None) -> str | None:
    scheme, _, token = (header or "").partition(" ")
    return token.strip() or None if scheme.lower() == "bearer" else None


async def _read(request: Request, limit: int) -> bytes | None:
    """The body, or None once it passes `limit` (checked while reading, not only from Content-Length)."""
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > limit:
        return None
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            return None
    return bytes(body)


def create_app(transport: SandboxTransport, max_body_bytes: int = MAX_BODY_BYTES) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.post("/internal/v1/sandbox-executions/{execution_id}/results", status_code=202)
    async def receive_results(execution_id: UUID, request: Request, authorization: str | None = Header(None)):
        """202 once the report is stored; 401 without a bearer token; 413 over the size limit."""
        token = _bearer(authorization)
        if token is None:
            return _problem(401, "A bearer token is required")
        body = await _read(request, max_body_bytes)
        if body is None:
            return _problem(413, f"The report is larger than {max_body_bytes} bytes")
        await transport.put_results(str(execution_id), body, token)
        return Response(status_code=202)

    return app
