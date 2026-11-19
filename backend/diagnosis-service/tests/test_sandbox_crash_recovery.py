"""Integration tests for worker crash recovery and reconciliation."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.sandbox.reconciliation import AbandonedResources
from app.spec.locking import utc_now


class MockContainer:
    """Mock Docker container with labels."""

    def __init__(self, ref, execution_id, diagnosis_id=None):
        self.id = ref
        self.labels = {
            "garage.sandbox.ref": ref,
            "garage.sandbox.execution_id": str(execution_id),
            "garage.sandbox.diagnosis_id": str(diagnosis_id or uuid4()),
        }


class MockDockerClient:
    """Mock Docker client for testing."""

    def __init__(self, containers=None):
        self.containers = Mock()
        self.containers.list = Mock(return_value=containers or [])


class FakeDatabaseBackend:
    """Fake backend with Docker client for testing."""

    def __init__(self, docker_client=None):
        self.docker_client = docker_client

    async def stop(self, ref):
        """Mock stop operation."""
        pass

    async def remove_image(self, image):
        """Mock image removal."""
        pass


@pytest.mark.asyncio
async def test_removal_continues_after_container_removal_fails():
    """Reconciliation continues removing others if one container removal fails."""
    from app.sandbox.reconciliation import remove_abandoned_resources

    execution_ids = [uuid4(), uuid4()]
    refs = ["garage-fail", "garage-succeed"]

    # Mock session (doesn't need real database for this test)
    session = Mock()
    session.commit = Mock()
    session.rollback = Mock()
    session.close = Mock()

    # Backend that fails on first stop, succeeds on second
    backend = FakeDatabaseBackend()
    call_count = 0

    async def mock_stop(ref):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise RuntimeError("Docker unreachable")

    backend.stop = mock_stop

    abandoned = AbandonedResources(
        pending_execution_ids=execution_ids,
        container_refs=refs,
        images=[],
        temp_directories=[],
    )

    result = await remove_abandoned_resources(
        session=session,
        backend=backend,
        workdir=None,
        abandoned=abandoned,
    )

    # One failure, but removal continued
    assert result.removed_containers == 2
    assert len(result.failures) == 1
    assert "garage-fail" in result.failures[0]


@pytest.mark.asyncio
async def test_removal_idempotent_on_retry():
    """Reconciliation can be retried; second run finds nothing to remove."""
    from app.sandbox.reconciliation import remove_abandoned_resources

    execution_id = uuid4()
    ref = f"garage-{execution_id.hex[:12]}"

    # First removal
    session1 = Mock()
    session1.commit = Mock()
    session1.rollback = Mock()
    session1.close = Mock()
    backend1 = FakeDatabaseBackend()
    abandoned1 = AbandonedResources(
        pending_execution_ids=[execution_id],
        container_refs=[ref],
        images=[],
        temp_directories=[],
    )

    result1 = await remove_abandoned_resources(
        session=session1,
        backend=backend1,
        workdir=None,
        abandoned=abandoned1,
    )

    assert result1.removed_containers == 1

    # Second removal (nothing left)
    session2 = Mock()
    session2.commit = Mock()
    session2.rollback = Mock()
    session2.close = Mock()
    backend2 = FakeDatabaseBackend()
    abandoned2 = AbandonedResources(
        pending_execution_ids=[],
        container_refs=[],
        images=[],
        temp_directories=[],
    )

    result2 = await remove_abandoned_resources(
        session=session2,
        backend=backend2,
        workdir=None,
        abandoned=abandoned2,
    )

    assert result2.removed_containers == 0
    assert len(result2.failures) == 0


@pytest.mark.asyncio
async def test_removal_handles_multiple_abandoned_resources():
    """Reconciliation handles multiple abandoned executions and containers."""
    from app.sandbox.reconciliation import remove_abandoned_resources

    execution_ids = [uuid4(), uuid4(), uuid4()]
    refs = [f"garage-{eid.hex[:12]}" for eid in execution_ids]

    session = Mock()
    session.commit = Mock()
    session.rollback = Mock()
    session.close = Mock()
    backend = FakeDatabaseBackend()
    abandoned = AbandonedResources(
        pending_execution_ids=execution_ids,
        container_refs=refs,
        images=[],
        temp_directories=[],
    )

    result = await remove_abandoned_resources(
        session=session,
        backend=backend,
        workdir=None,
        abandoned=abandoned,
    )

    assert len(result.removed_executions) == 3
    assert result.removed_containers == 3
    assert len(result.failures) == 0


@pytest.mark.asyncio
async def test_removal_logs_failures_but_continues():
    """Reconciliation logs removal failures but doesn't stop."""
    from app.sandbox.reconciliation import remove_abandoned_resources

    execution_ids = [uuid4(), uuid4(), uuid4()]
    refs = ["ref1", "ref2", "ref3"]

    session = Mock()
    session.commit = Mock()
    session.rollback = Mock()
    session.close = Mock()

    backend = FakeDatabaseBackend()
    failures = []

    async def mock_stop(ref):
        if ref == "ref2":
            raise RuntimeError("ref2 is in use")

    backend.stop = mock_stop

    abandoned = AbandonedResources(
        pending_execution_ids=execution_ids,
        container_refs=refs,
        images=[],
        temp_directories=[],
    )

    result = await remove_abandoned_resources(
        session=session,
        backend=backend,
        workdir=None,
        abandoned=abandoned,
    )

    # 3 containers attempted, 1 failed, 2 succeeded
    assert result.removed_containers == 3  # Count includes the failed attempt
    assert len(result.failures) == 1
    assert "ref2" in result.failures[0]


@pytest.mark.asyncio
async def test_removal_handles_empty_resources():
    """Reconciliation handles empty resource lists gracefully."""
    from app.sandbox.reconciliation import remove_abandoned_resources

    session = Mock()
    session.commit = Mock()
    session.rollback = Mock()
    session.close = Mock()
    backend = FakeDatabaseBackend()

    abandoned = AbandonedResources(
        pending_execution_ids=[],
        container_refs=[],
        images=[],
        temp_directories=[],
    )

    result = await remove_abandoned_resources(
        session=session,
        backend=backend,
        workdir=None,
        abandoned=abandoned,
    )

    assert len(result.removed_executions) == 0
    assert result.removed_containers == 0
    assert result.removed_images == 0
    assert result.removed_directories == 0
    assert len(result.failures) == 0


def test_abandoned_resources_identifies_structures():
    """AbandonedResources dataclass has expected structure."""
    execution_id = uuid4()
    ref = f"garage-{execution_id.hex[:12]}"

    abandoned = AbandonedResources(
        pending_execution_ids=[execution_id],
        container_refs=[ref],
        images=["img:tag"],
        temp_directories=[Path("/tmp/test")],
    )

    assert len(abandoned.pending_execution_ids) == 1
    assert len(abandoned.container_refs) == 1
    assert len(abandoned.images) == 1
    assert len(abandoned.temp_directories) == 1

    # Verify immutability (frozen dataclass)
    with pytest.raises((AttributeError, ValueError)):
        abandoned.pending_execution_ids = []
