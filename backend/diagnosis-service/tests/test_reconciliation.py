"""Tests for sandbox resource reconciliation and identification."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from unittest.mock import Mock
import asyncio

from app.sandbox.reconciliation import AbandonedResources, RemovalResult, identify_abandoned_resources, remove_abandoned_resources
from app.spec.locking import utc_now


def test_abandoned_resources_dataclass_is_frozen():
    """AbandonedResources is immutable."""
    abandoned = AbandonedResources(
        pending_execution_ids=[],
        container_refs=[],
        images=[],
        temp_directories=[],
    )

    try:
        abandoned.pending_execution_ids = [uuid4()]
        assert False, "Should not be able to mutate frozen dataclass"
    except (AttributeError, ValueError):
        pass  # Expected


def test_identify_abandoned_resources_accepts_parameters():
    """identify_abandoned_resources() has the right signature."""
    import inspect

    sig = inspect.signature(identify_abandoned_resources)
    params = list(sig.parameters.keys())

    assert "session" in params
    assert "docker_client" in params
    assert "workdir" in params
    assert "deadline_offset_seconds" in params
    assert "now" in params


def test_identify_abandoned_resources_has_docstring():
    """Function has proper documentation."""
    assert identify_abandoned_resources.__doc__ is not None
    assert "abandoned" in identify_abandoned_resources.__doc__.lower()
    assert "deadline" in identify_abandoned_resources.__doc__.lower()


def test_abandoned_resources_has_all_fields():
    """AbandonedResources has the expected fields."""
    execution_id = uuid4()
    abandoned = AbandonedResources(
        pending_execution_ids=[execution_id],
        container_refs=["garage-abc123"],
        images=["garage-sandbox/abc:xyz"],
        temp_directories=[Path("/tmp/garage-sandbox-abc")],
    )

    assert abandoned.pending_execution_ids == [execution_id]
    assert abandoned.container_refs == ["garage-abc123"]
    assert abandoned.images == ["garage-sandbox/abc:xyz"]
    assert abandoned.temp_directories == [Path("/tmp/garage-sandbox-abc")]


def test_abandoned_resources_field_types():
    """AbandonedResources fields have correct types."""
    abandoned = AbandonedResources(
        pending_execution_ids=[],
        container_refs=[],
        images=[],
        temp_directories=[],
    )

    assert isinstance(abandoned.pending_execution_ids, list)
    assert isinstance(abandoned.container_refs, list)
    assert isinstance(abandoned.images, list)
    assert isinstance(abandoned.temp_directories, list)


def test_identify_abandoned_resources_returns_abandoned_resources():
    """identify_abandoned_resources() returns AbandonedResources object."""
    mock_session = Mock()
    mock_session.query.return_value.filter.return_value.all.return_value = []

    result = identify_abandoned_resources(
        session=mock_session,
        docker_client=None,
        workdir=None,
    )

    assert isinstance(result, AbandonedResources)
    assert result.pending_execution_ids == []
    assert result.container_refs == []
    assert result.images == []
    assert result.temp_directories == []


def test_identify_abandoned_resources_uses_default_now():
    """When now is not provided, uses current UTC time."""
    mock_session = Mock()
    mock_session.query.return_value.filter.return_value.all.return_value = []

    before = utc_now()
    result = identify_abandoned_resources(
        session=mock_session,
        docker_client=None,
        workdir=None,
        now=None,  # Will default to utc_now()
    )
    after = utc_now()

    # Function should have run between before and after
    assert result is not None


def test_abandoned_resources_empty_lists_valid():
    """AbandonedResources with empty lists is valid (nothing abandoned)."""
    abandoned = AbandonedResources(
        pending_execution_ids=[],
        container_refs=[],
        images=[],
        temp_directories=[],
    )

    # Should represent "nothing to clean up"
    assert len(abandoned.pending_execution_ids) == 0
    assert len(abandoned.container_refs) == 0
    assert len(abandoned.images) == 0
    assert len(abandoned.temp_directories) == 0


def test_removal_result_dataclass_is_frozen():
    """RemovalResult is immutable."""
    result = RemovalResult(
        removed_executions=[],
        removed_containers=0,
        removed_images=0,
        removed_directories=0,
        failures=[],
    )

    try:
        result.removed_containers = 5
        assert False, "Should not be able to mutate frozen dataclass"
    except (AttributeError, ValueError):
        pass  # Expected


def test_removal_result_has_all_fields():
    """RemovalResult has the expected fields."""
    execution_id = uuid4()
    result = RemovalResult(
        removed_executions=[execution_id],
        removed_containers=3,
        removed_images=2,
        removed_directories=1,
        failures=["error 1", "error 2"],
    )

    assert result.removed_executions == [execution_id]
    assert result.removed_containers == 3
    assert result.removed_images == 2
    assert result.removed_directories == 1
    assert len(result.failures) == 2


def test_remove_abandoned_resources_accepts_parameters():
    """remove_abandoned_resources() has the right signature."""
    import inspect

    sig = inspect.signature(remove_abandoned_resources)
    params = list(sig.parameters.keys())

    assert "session" in params
    assert "backend" in params
    assert "workdir" in params
    assert "abandoned" in params


def test_remove_abandoned_resources_is_async():
    """remove_abandoned_resources() is an async function."""
    import inspect

    assert inspect.iscoroutinefunction(remove_abandoned_resources)


def test_remove_abandoned_resources_returns_removal_result():
    """remove_abandoned_resources() returns RemovalResult object."""
    mock_session = Mock()
    mock_backend = Mock()
    mock_backend.stop = Mock()
    mock_backend.remove_image = Mock()

    abandoned = AbandonedResources(
        pending_execution_ids=[],
        container_refs=[],
        images=[],
        temp_directories=[],
    )

    # Need to run async function
    async def test():
        result = await remove_abandoned_resources(
            session=mock_session,
            backend=mock_backend,
            workdir=None,
            abandoned=abandoned,
        )
        return result

    result = asyncio.run(test())
    assert isinstance(result, RemovalResult)
    assert result.removed_containers == 0
    assert result.removed_images == 0


def test_removal_result_with_failures():
    """RemovalResult can track errors that occurred."""
    result = RemovalResult(
        removed_executions=[],
        removed_containers=1,
        removed_images=0,
        removed_directories=0,
        failures=["Network 'garage-123' in use", "Image not found"],
    )

    # Should show both successes and failures
    assert result.removed_containers == 1
    assert len(result.failures) == 2
    assert "Network 'garage-123' in use" in result.failures
