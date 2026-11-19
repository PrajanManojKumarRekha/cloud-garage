"""Tests for sandbox execution lifecycle tracking."""

from datetime import datetime, timezone, timedelta
from uuid import uuid4


def test_sandbox_lifecycle_module_exists():
    """Module can be imported without errors."""
    from app.storage.sandbox_lifecycle import update_execution_activity, get_execution_metadata

    assert callable(update_execution_activity)
    assert callable(get_execution_metadata)


def test_update_execution_activity_accepts_parameters():
    """update_execution_activity() accepts the right parameters."""
    from app.storage.sandbox_lifecycle import update_execution_activity
    from app.spec.locking import utc_now
    import inspect

    sig = inspect.signature(update_execution_activity)
    params = list(sig.parameters.keys())

    assert "session" in params
    assert "execution_id" in params
    assert "now" in params


def test_get_execution_metadata_accepts_parameters():
    """get_execution_metadata() accepts the right parameters."""
    from app.storage.sandbox_lifecycle import get_execution_metadata
    import inspect

    sig = inspect.signature(get_execution_metadata)
    params = list(sig.parameters.keys())

    assert "session" in params
    assert "execution_id" in params


def test_lifecycle_functions_have_docstrings():
    """Lifecycle functions have proper documentation."""
    from app.storage.sandbox_lifecycle import update_execution_activity, get_execution_metadata

    assert update_execution_activity.__doc__ is not None
    assert get_execution_metadata.__doc__ is not None
    assert "last_activity_at" in update_execution_activity.__doc__
    assert "reconciliation" in get_execution_metadata.__doc__.lower()


def test_sandbox_execution_record_has_lifecycle_fields():
    """SandboxExecutionRecord model includes lifecycle fields."""
    from app.storage.models import SandboxExecutionRecord
    import inspect

    # Get type hints for the model
    hints = SandboxExecutionRecord.__annotations__

    assert "worker_id" in hints
    assert "last_activity_at" in hints
    assert "created_at" in hints


def test_lifecycle_field_annotations():
    """Lifecycle fields have correct type annotations."""
    from app.storage.models import SandboxExecutionRecord
    from datetime import datetime
    from typing import get_args, get_origin

    hints = SandboxExecutionRecord.__annotations__

    # worker_id should be optional str
    worker_id_hint = hints["worker_id"]
    # It's Mapped[str | None], so extract the inner type
    assert "str" in str(worker_id_hint)

    # last_activity_at should be datetime
    last_activity_hint = hints["last_activity_at"]
    assert "datetime" in str(last_activity_hint)
