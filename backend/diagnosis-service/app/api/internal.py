"""Internal endpoints, called from sandboxes and never routed by the gateway (it only forwards /api/v1/...).

POST /internal/v1/sandbox-executions/{executionId}/results: a sandbox's harness reports all its runs with the
bearer token issued for that execution. The token is checked before the body is looked at, and it is never
logged or echoed.
"""

import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api import problems
from app.api.dependencies import get_db
from app.storage.sandbox import (
    BadToken, ExecutionClosed, InvalidResults, UnknownExecution, check_token, record_results,
)

router = APIRouter(prefix="/internal/v1/sandbox-executions", tags=["internal"], include_in_schema=False)

NOT_AN_OBJECT = [{"path": "(body)", "message": "must be an object with a results list"}]


def _problem(problem: problems.ProblemDetail, errors: list[dict] | None = None) -> JSONResponse:
    content = problem.to_dict()
    if errors is not None:
        content["errors"] = errors
    return JSONResponse(status_code=problem.status, content=content, media_type="application/problem+json")


def _bearer(header: str | None) -> str | None:
    if not header:
        return None
    scheme, _, token = header.partition(" ")
    return token.strip() or None if scheme.lower() == "bearer" else None


@router.post("/{execution_id}/results", status_code=204)
async def receive_results(
    execution_id: str,
    request: Request,
    authorization: str | None = Header(None),
    db: Session = Depends(get_db),
):
    """204 when the runs are recorded; 401 missing or wrong token; 404 unknown execution; 409 already reported,
    failed or past its deadline; 422 invalid body or runs, with every problem in `errors`."""
    token = _bearer(authorization)
    if token is None:
        return _problem(problems.unauthorized("A bearer token is required"))
    try:
        body = await request.json()
    except ValueError:
        body = None

    def _record():
        try:
            check_token(db, execution_id, token)
            if not isinstance(body, dict):
                db.rollback()
                return _problem(problems.unprocessable("The body is not a results object"), NOT_AN_OBJECT)
            record_results(db, execution_id, token, body.get("results"), now=datetime.now(timezone.utc))
            db.commit()
            return Response(status_code=204)
        except UnknownExecution:
            db.rollback()
            return _problem(problems.not_found("No such sandbox execution"))
        except BadToken:
            db.rollback()
            return _problem(problems.unauthorized("The token does not match this execution"))
        except ExecutionClosed as closed:
            db.commit()  # keeps a TIMED_OUT set by this late report
            return _problem(problems.conflict(str(closed)))
        except InvalidResults as invalid:
            db.rollback()
            errors = [{"path": p.path, "message": p.message} for p in invalid.problems]
            return _problem(problems.unprocessable("The runs break the rules"), errors)

    return await asyncio.to_thread(_record)
