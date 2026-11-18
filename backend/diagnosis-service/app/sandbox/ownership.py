"""Ownership and activity metadata for sandbox resources.

Resources (Docker containers, networks, images) created during a sandbox run are
labeled with metadata so cleanup can distinguish:
- Which worker created this resource
- When it was created
- Which diagnosis/execution owns it

This metadata enables selective cleanup: abandoned resources are removed while
active measurements are preserved.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class OwnershipLabels:
    """Ownership metadata for a sandbox resource."""

    execution_id: str  # UUID as string; identifies which variant run this is
    diagnosis_id: str  # UUID as string; identifies which diagnosis this belongs to
    created_at: str  # ISO 8601 timestamp; when the resource was created
    worker_id: str  # Opaque string; hostname or ID of the worker that created it


def build_ownership_labels(
    execution_id: UUID,
    diagnosis_id: UUID,
    worker_id: str,
    created_at: datetime,
) -> dict[str, str]:
    """Return Docker label dict with ownership metadata.

    Docker labels are stored as strings, so UUIDs and timestamps are serialized.
    Keys use the prefix "garage.sandbox." to avoid colliding with other labels.

    Args:
        execution_id: UUID of the sandbox execution record
        diagnosis_id: UUID of the diagnosis
        worker_id: Identifier of the worker that created this resource
        created_at: When the resource was created

    Returns:
        Dict suitable for passing to Docker container/image labels.
        Example: {
            "garage.sandbox.execution_id": "abc123...",
            "garage.sandbox.diagnosis_id": "def456...",
            "garage.sandbox.created_at": "2026-11-18T15:30:00+00:00",
            "garage.sandbox.worker_id": "worker-1",
        }
    """
    return {
        "garage.sandbox.execution_id": str(execution_id),
        "garage.sandbox.diagnosis_id": str(diagnosis_id),
        "garage.sandbox.created_at": created_at.isoformat(),
        "garage.sandbox.worker_id": worker_id,
    }
