"""Remove the raw repository code stored for a diagnosis once it is no longer needed.

`analysis_context.files` holds file contents only so the job can build its prompt. Nothing else reads
them, so they are emptied as soon as the run is over, and anything a crash or an unexpected error
leaves behind is swept up later. The project context, the warnings and `filesRead` (which files were
read) stay; only the contents go. Contents are never logged here.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import text

from app.jobs.lifecycle import JobState

logger = logging.getLogger(__name__)

# A run that has not settled an hour after its last change was interrupted (it never ends up resumed).
STALE_AFTER = timedelta(hours=1)
SWEEP_INTERVAL_SECONDS = 600

_FINISHED = "status IN ('COMPLETED', 'FAILED')"
# CASE keeps jsonb_array_length from running on a value that is not an array.
_PURGE = (
    "UPDATE diagnoses SET analysis_context = jsonb_set(analysis_context, '{files}', '[]'::jsonb) "
    "WHERE CASE WHEN jsonb_typeof(analysis_context -> 'files') = 'array' "
    "THEN jsonb_array_length(analysis_context -> 'files') ELSE 0 END > 0"
)


def purge_raw_code(session_factory: Any, diagnosis_id: UUID) -> int:
    """Empty the stored file contents of one diagnosis, but only once it is COMPLETED or FAILED."""
    with session_factory() as session:
        result = session.execute(text(f"{_PURGE} AND id = :id AND {_FINISHED}"), {"id": diagnosis_id})
        session.commit()
        return result.rowcount


def purge_stale_raw_code(session_factory: Any, now: datetime | None = None) -> int:
    """Empty the stored file contents of every finished diagnosis, and of any whose run was interrupted."""
    cutoff = (now or datetime.now(timezone.utc)) - STALE_AFTER
    with session_factory() as session:
        result = session.execute(
            text(f"{_PURGE} AND ({_FINISHED} OR updated_at < :cutoff)"), {"cutoff": cutoff}
        )
        session.commit()
        return result.rowcount


async def run_and_clean(runner: Any, job_id: UUID, diagnosis_id: UUID, session_factory: Any) -> JobState:
    """Run the job until it settles, return its state, and remove stored code even if it raised."""
    try:
        return await runner.run_until_settled(job_id)
    finally:
        try:
            await asyncio.to_thread(purge_raw_code, session_factory, diagnosis_id)
        except Exception:
            logger.exception("Could not remove stored repository code for diagnosis %s", diagnosis_id)


async def keep_sweeping(session_factory: Any, interval: float = SWEEP_INTERVAL_SECONDS) -> None:
    """Sweep now and then for the life of the service; one failed sweep never stops the loop."""
    while True:
        try:
            removed = await asyncio.to_thread(purge_stale_raw_code, session_factory)
            if removed:
                logger.info("Removed stored repository code from %s diagnoses", removed)
        except Exception:
            logger.exception("Sweeping stored repository code failed")
        await asyncio.sleep(interval)
