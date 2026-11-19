"""Tests for sandbox ownership metadata."""

from datetime import datetime, timezone
from uuid import UUID

from app.sandbox.ownership import OwnershipLabels, build_ownership_labels


def test_build_ownership_labels_serializes_to_strings():
    """Ownership metadata converts UUIDs and timestamps to string labels."""
    execution_id = UUID("12345678-1234-5678-1234-567812345678")
    diagnosis_id = UUID("87654321-4321-8765-4321-876543218765")
    worker_id = "worker-prod-1"
    created_at = datetime(2026, 11, 18, 15, 30, 0, tzinfo=timezone.utc)

    labels = build_ownership_labels(execution_id, diagnosis_id, worker_id, created_at)

    # Assert labels is a dict with string keys and values
    assert isinstance(labels, dict)
    for key, value in labels.items():
        assert isinstance(key, str)
        assert isinstance(value, str)

    # Assert values are correct
    assert labels["garage.sandbox.execution_id"] == "12345678-1234-5678-1234-567812345678"
    assert labels["garage.sandbox.diagnosis_id"] == "87654321-4321-8765-4321-876543218765"
    assert labels["garage.sandbox.worker_id"] == "worker-prod-1"
    assert labels["garage.sandbox.created_at"] == "2026-11-18T15:30:00+00:00"


def test_build_ownership_labels_uses_iso_format_for_timestamp():
    """Timestamps are serialized as ISO 8601 for consistency."""
    execution_id = UUID("12345678-1234-5678-1234-567812345678")
    diagnosis_id = UUID("87654321-4321-8765-4321-876543218765")
    worker_id = "test-worker"
    # Timezone-aware datetime
    created_at = datetime(2026, 11, 18, 15, 30, 45, 123456, tzinfo=timezone.utc)

    labels = build_ownership_labels(execution_id, diagnosis_id, worker_id, created_at)

    # ISO 8601 format includes timezone
    assert labels["garage.sandbox.created_at"].startswith("2026-11-18T15:30:45")
    assert "+00:00" in labels["garage.sandbox.created_at"]


def test_ownership_labels_dataclass_is_frozen():
    """OwnershipLabels cannot be mutated after creation."""
    labels = OwnershipLabels(
        execution_id="abc123",
        diagnosis_id="def456",
        created_at="2026-11-18T15:30:00+00:00",
        worker_id="worker-1",
    )

    # Frozen dataclasses raise an error on mutation
    try:
        labels.worker_id = "worker-2"
        assert False, "Should have raised FrozenInstanceError"
    except (AttributeError, ValueError):
        # Different Python versions may raise different exceptions
        pass


def test_build_ownership_labels_handles_different_worker_ids():
    """Worker ID can be any opaque string (hostname, UUID, pod name, etc.)."""
    execution_id = UUID("12345678-1234-5678-1234-567812345678")
    diagnosis_id = UUID("87654321-4321-8765-4321-876543218765")
    created_at = datetime.now(tz=timezone.utc)

    # Test various worker ID formats
    for worker_id in [
        "localhost",
        "worker-prod-1",
        "k8s-pod-abc123def456",
        "192.168.1.1",
        "12345678-1234-5678-1234-567812345678",
    ]:
        labels = build_ownership_labels(execution_id, diagnosis_id, worker_id, created_at)
        assert labels["garage.sandbox.worker_id"] == worker_id
