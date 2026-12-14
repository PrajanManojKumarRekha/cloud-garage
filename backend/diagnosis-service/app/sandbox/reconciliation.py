"""Identify and reconcile abandoned sandbox resources.

After a worker crash, resources (containers, networks, images, temp directories)
may be left behind. This module identifies which ones are abandoned and safe to remove,
while preserving active measurements.
"""

import logging
import shutil
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.sandbox.docker_backend import DockerBackend
from app.spec.locking import utc_now
from app.storage.models import SandboxExecutionRecord
from app.storage.sandbox import fail_execution

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AbandonedResources:
    """Resources identified as safe to remove."""

    pending_execution_ids: list[UUID]  # PENDING executions past deadline
    container_refs: list[str]  # refs of containers without active executions
    images: list[str]  # image names with no active references
    temp_directories: list[Path]  # filesystem paths


@dataclass(frozen=True)
class RemovalResult:
    """Results of removing abandoned resources."""

    removed_executions: list[UUID]  # Executions marked TIMED_OUT
    removed_containers: int  # Number of containers removed
    removed_images: int  # Number of images removed
    removed_directories: int  # Number of directories removed
    failures: list[str]  # Errors encountered during removal (non-fatal)


def identify_abandoned_resources(
    session: Session,
    docker_client,
    workdir: Path | None,
    deadline_offset_seconds: int = 300,
    now: datetime | None = None,
) -> AbandonedResources:
    """Find resources safe to remove.

    A resource is abandoned if:
    - Execution is PENDING but past its deadline (harness never reported)
    - Container has an execution_id label but that execution doesn't exist or isn't PENDING
    - Image is tagged with garage.sandbox but no PENDING execution references it
    - Temp directory has a name pattern but no matching diagnosis/execution exists

    Args:
        session: SQLAlchemy session for database queries
        docker_client: Docker client (or None for testing)
        workdir: Root directory for temp directories (or None if not tracking)
        deadline_offset_seconds: Grace period after deadline before marking overdue
        now: Current timestamp (defaults to utc_now())

    Returns:
        AbandonedResources with lists of things safe to remove
    """
    if now is None:
        now = utc_now()

    # 1. Find PENDING executions past deadline
    deadline_threshold = now - timedelta(seconds=deadline_offset_seconds)
    overdue_executions = session.query(SandboxExecutionRecord).filter(
        SandboxExecutionRecord.status == "PENDING",
        SandboxExecutionRecord.deadline_at <= deadline_threshold,
    ).all()

    abandoned_execution_ids = [exe.id for exe in overdue_executions]

    # 2. Find containers with orphaned execution_id labels
    # (execution_id in label but not in database, or not PENDING)
    container_refs = []
    if docker_client is not None:
        try:
            from app.sandbox.docker_backend import LABEL

            containers = docker_client.containers.list(all=True, filters={"label": LABEL})
            active_execution_ids = {
                exe.id for exe in session.query(SandboxExecutionRecord).filter(
                    SandboxExecutionRecord.status == "PENDING"
                ).all()
            }

            for container in containers:
                labels = container.labels or {}
                # Look for the execution_id label added by ownership tracking
                execution_id_str = labels.get("garage.sandbox.execution_id")
                if execution_id_str:
                    try:
                        execution_id = UUID(execution_id_str)
                        # If execution doesn't exist or isn't PENDING, container is orphaned
                        if execution_id not in active_execution_ids:
                            ref = labels.get(LABEL)
                            if ref:
                                container_refs.append(ref)
                    except (ValueError, TypeError):
                        # Malformed UUID in label; treat as orphaned
                        ref = labels.get(LABEL)
                        if ref:
                            container_refs.append(ref)
        except Exception:
            # Docker unavailable or error querying containers; skip this step
            pass

    # 3. Find images with no active references
    # (For now, we don't actively clean images; this is placeholder for future)
    images = []

    # 4. Find temp directories with no matching execution
    # (For now, we don't scan workdir; that requires parsing directory names)
    temp_directories = []

    return AbandonedResources(
        pending_execution_ids=abandoned_execution_ids,
        container_refs=container_refs,
        images=images,
        temp_directories=temp_directories,
    )


async def remove_abandoned_resources(
    session: Session,
    backend: DockerBackend,
    workdir: Path | None,
    abandoned: AbandonedResources,
) -> RemovalResult:
    """Remove abandoned resources and settle executions. Idempotent.

    Removal is done in this order:
    1. Mark pending executions as TIMED_OUT in database
    2. Remove Docker containers by ref
    3. Remove Docker images
    4. Remove temp directories

    If any step fails, it is logged but doesn't stop the process. The caller
    can retry; idempotent design means repeated calls are safe.

    Args:
        session: SQLAlchemy session for database updates
        backend: DockerBackend for container/image removal
        workdir: Root directory for temp files (or None)
        abandoned: AbandonedResources from identify_abandoned_resources()

    Returns:
        RemovalResult with counts and any errors encountered
    """
    failures = []
    removed_count = 0

    # 1. Settle PENDING executions (mark as TIMED_OUT)
    for execution_id in abandoned.pending_execution_ids:
        try:
            fail_execution(session, execution_id, "Reconciliation: execution deadline exceeded")
            session.commit()
        except Exception as e:
            failures.append(f"Could not settle execution {execution_id}: {str(e)}")
            session.rollback()

    # 2. Remove containers by ref
    for ref in abandoned.container_refs:
        try:
            await backend.stop(ref)
        except Exception as e:
            failures.append(f"Could not remove container {ref}: {str(e)}")

    # 3. Remove images
    for image in abandoned.images:
        try:
            await backend.remove_image(image)
        except Exception as e:
            failures.append(f"Could not remove image {image}: {str(e)}")

    # 4. Remove temp directories
    for directory in abandoned.temp_directories:
        try:
            if directory.exists():
                shutil.rmtree(directory)
        except FileNotFoundError:
            pass  # Already gone, that's fine
        except Exception as e:
            failures.append(f"Could not remove directory {directory}: {str(e)}")

    # Log any failures for operator visibility
    for failure in failures:
        logger.warning("Reconciliation failure: %s", failure)

    return RemovalResult(
        removed_executions=abandoned.pending_execution_ids,
        removed_containers=len(abandoned.container_refs),
        removed_images=len(abandoned.images),
        removed_directories=len(abandoned.temp_directories),
        failures=failures,
    )
