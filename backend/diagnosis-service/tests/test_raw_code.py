"""The clean-up wrapper and the sweep loop, without a database."""

import asyncio
import logging
import time
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.api import raw_code

JOB, DIAGNOSIS, FACTORY = uuid4(), uuid4(), object()


@pytest.fixture
def purge(monkeypatch):
    calls = []
    mock = MagicMock(side_effect=lambda factory, diagnosis_id: calls.append(("purge", factory, diagnosis_id)) or 1)
    monkeypatch.setattr(raw_code, "purge_raw_code", mock)
    return mock, calls


@pytest.mark.asyncio
async def test_the_code_is_removed_after_the_run_settles(purge):
    mock, calls = purge
    runner = MagicMock()
    runner.run_until_settled = AsyncMock(side_effect=lambda job_id: calls.append(("run", job_id)))

    await raw_code.run_and_clean(runner, JOB, DIAGNOSIS, FACTORY)

    assert calls == [("run", JOB), ("purge", FACTORY, DIAGNOSIS)]


@pytest.mark.asyncio
async def test_the_code_is_removed_even_when_the_run_raises_and_the_error_is_not_hidden(purge):
    mock, calls = purge
    runner = MagicMock()
    runner.run_until_settled = AsyncMock(side_effect=RuntimeError("database went away"))

    with pytest.raises(RuntimeError, match="database went away"):
        await raw_code.run_and_clean(runner, JOB, DIAGNOSIS, FACTORY)

    assert calls == [("purge", FACTORY, DIAGNOSIS)]


@pytest.mark.asyncio
async def test_a_failed_purge_is_logged_and_does_not_fail_the_run(monkeypatch, caplog):
    monkeypatch.setattr(raw_code, "purge_raw_code", MagicMock(side_effect=RuntimeError("no connection")))
    runner = MagicMock()
    runner.run_until_settled = AsyncMock()

    with caplog.at_level(logging.ERROR):
        await raw_code.run_and_clean(runner, JOB, DIAGNOSIS, FACTORY)

    assert "Could not remove stored repository code" in caplog.text and str(DIAGNOSIS) in caplog.text


@pytest.mark.asyncio
async def test_a_failed_purge_never_replaces_the_runs_own_error(monkeypatch):
    monkeypatch.setattr(raw_code, "purge_raw_code", MagicMock(side_effect=OSError("purge broke")))
    runner = MagicMock()
    runner.run_until_settled = AsyncMock(side_effect=RuntimeError("the real problem"))

    with pytest.raises(RuntimeError, match="the real problem"):
        await raw_code.run_and_clean(runner, JOB, DIAGNOSIS, FACTORY)


@pytest.mark.asyncio
async def test_the_sweep_repeats_and_one_failure_does_not_stop_it(monkeypatch, caplog):
    attempts = []

    def sweep(factory):
        attempts.append(factory)
        if len(attempts) == 1:
            raise RuntimeError("database restarting")
        return 0

    monkeypatch.setattr(raw_code, "purge_stale_raw_code", sweep)
    task = asyncio.create_task(raw_code.keep_sweeping(FACTORY, interval=0.01))

    with caplog.at_level(logging.ERROR):
        deadline = time.monotonic() + 15  # finishes at once when it works; a long limit only matters when it fails
        while len(attempts) < 3 and time.monotonic() < deadline:
            await asyncio.sleep(0.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert len(attempts) >= 3 and all(a is FACTORY for a in attempts)
    assert "Sweeping stored repository code failed" in caplog.text
