"""Sandbox executions: one per variant run, a token only its harness holds, and results accepted exactly once.

PostgreSQL only (storage marker)."""

import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.storage.models import SandboxExecutionRecord
from app.storage.sandbox import (
    BadToken, ExecutionClosed, InvalidResults, UnknownExecution, create_execution, expire_overdue, fail_execution,
    list_executions, record_results,
)
from test_recommendation_storage import prepare
from test_storage import database, session  # noqa: F401  (PostgreSQL fixtures)

pytestmark = pytest.mark.storage

NOW = datetime(2026, 10, 30, 12, tzinfo=timezone.utc)
DEADLINE = NOW + timedelta(minutes=10)


def run(number: int, variant: str = "sandboxA", **changes) -> dict:
    # The default spec: 3 runs, seed 0, metric latencyP95, gate testsPass + maxErrorRate.
    return {"variantId": variant, "runNumber": number, "seed": number - 1, "source": "sandbox", "outcome": "ok",
            "metrics": {"latencyP95": 120.0 + number},
            "correctness": [{"type": "testsPass", "passed": True},
                            {"type": "maxErrorRate", "passed": True, "observed": 0.0}],
            "startedAt": "2026-10-30T12:01:00Z", "finishedAt": "2026-10-30T12:01:30Z", **changes}


RUNS = [run(1), run(2), run(3)]


@pytest.fixture
def execution(session):  # noqa: F811
    diagnosis, _ = prepare(session)
    execution_id, token = create_execution(session, diagnosis.id, "sandboxA", DEADLINE)
    return session, diagnosis.id, execution_id, token


def problems(raised) -> list[tuple[str, str]]:
    return [(p.path, p.message) for p in raised.value.problems]


def test_only_the_token_s_hash_is_stored(execution):
    session, _, execution_id, token = execution

    row = session.get(SandboxExecutionRecord, execution_id)
    assert len(token) >= 40
    assert bytes(row.token_sha256) == hashlib.sha256(token.encode()).digest()
    dumped = session.execute(text("SELECT row_to_json(e)::text FROM sandbox_executions e WHERE id = :id"),
                             {"id": execution_id}).scalar_one()
    assert token not in dumped
    assert (row.status, row.results, row.error) == ("PENDING", None, None)


def test_every_execution_gets_its_own_token(execution):
    session, diagnosis_id, _, token = execution

    _, other = create_execution(session, diagnosis_id, "sandboxB", DEADLINE)

    assert other != token


def test_valid_results_are_recorded_once(execution):
    session, diagnosis_id, execution_id, token = execution

    record_results(session, execution_id, token, RUNS, now=NOW)

    [listed] = list_executions(session, diagnosis_id)
    assert (listed.id, listed.variant_id, listed.status, listed.results) == (execution_id, "sandboxA", "REPORTED", RUNS)
    with pytest.raises(ExecutionClosed, match="REPORTED"):
        record_results(session, execution_id, token, [run(1), run(2), run(3, metrics={"latencyP95": 1.0})], now=NOW)
    assert list_executions(session, diagnosis_id)[0].results == RUNS


def test_a_wrong_token_is_refused_and_nothing_changes(execution):
    session, diagnosis_id, execution_id, token = execution

    with pytest.raises(BadToken):
        record_results(session, execution_id, token + "x", RUNS, now=NOW)

    assert list_executions(session, diagnosis_id)[0].status == "PENDING"


def test_a_token_from_another_execution_is_refused(execution):
    session, diagnosis_id, execution_id, _ = execution
    _, other_token = create_execution(session, diagnosis_id, "sandboxB", DEADLINE)

    with pytest.raises(BadToken):
        record_results(session, execution_id, other_token, RUNS, now=NOW)


def test_an_unknown_execution_is_reported(execution):
    session, _, _, token = execution

    with pytest.raises(UnknownExecution):
        record_results(session, "00000000-0000-4000-8000-000000000000", token, RUNS, now=NOW)


@pytest.mark.parametrize("results, expected", [
    ([run(1), run(2)], [("results", "run 3 is missing; the spec asks for 3 runs")]),
    ([run(1, variant="sandboxB"), run(2), run(3)],
     [("results[0].variantId", "must be sandboxA, the variant this execution measured (got sandboxB)")]),
    ([run(1, source="simulated"), run(2), run(3)], [("results[0].source", "must be sandbox (got simulated)")]),
    ([run(1, seed=7), run(2), run(3)], [("results[0].seed", "seed 7 should be 0 (the spec's seed 0 + run number 1 - 1)")]),
    ([run(1), run(2), run(3), run(3)], [("results[3]", "run 3 of sandboxA appears more than once")]),
    ("not a list", [("results", "must be a list")]),
], ids=["missing run", "another variant", "not from a sandbox", "wrong seed", "duplicate run", "not a list"])
def test_results_that_break_the_rules_are_refused_with_every_problem(execution, results, expected):
    session, diagnosis_id, execution_id, token = execution

    with pytest.raises(InvalidResults) as raised:
        record_results(session, execution_id, token, results, now=NOW)

    assert problems(raised) == expected
    assert list_executions(session, diagnosis_id)[0].status == "PENDING"


def test_results_after_the_deadline_close_the_execution_as_timed_out(execution):
    session, diagnosis_id, execution_id, token = execution

    with pytest.raises(ExecutionClosed, match="TIMED_OUT"):
        record_results(session, execution_id, token, RUNS, now=DEADLINE + timedelta(seconds=1))

    assert list_executions(session, diagnosis_id)[0].status == "TIMED_OUT"


def test_a_failed_execution_keeps_its_reason_and_takes_no_results(execution):
    session, diagnosis_id, execution_id, token = execution

    fail_execution(session, execution_id, "the image did not build")

    listed = list_executions(session, diagnosis_id)[0]
    assert (listed.status, listed.error) == ("FAILED", "the image did not build")
    with pytest.raises(ExecutionClosed, match="FAILED"):
        record_results(session, execution_id, token, RUNS, now=NOW)


def test_a_reported_execution_cannot_be_failed_afterwards(execution):
    session, diagnosis_id, execution_id, token = execution
    record_results(session, execution_id, token, RUNS, now=NOW)

    assert fail_execution(session, execution_id, "too late") is False
    assert list_executions(session, diagnosis_id)[0].status == "REPORTED"


def test_overdue_executions_are_timed_out_and_settled_ones_are_left_alone(execution):
    session, diagnosis_id, execution_id, token = execution
    reported, reported_token = create_execution(session, diagnosis_id, "sandboxB", DEADLINE)
    record_results(session, reported, reported_token, [run(n, variant="sandboxB") for n in (1, 2, 3)], now=NOW)

    assert expire_overdue(session, diagnosis_id, DEADLINE + timedelta(seconds=1)) == 1

    statuses = {e.variant_id: (e.status, e.error) for e in list_executions(session, diagnosis_id)}
    assert statuses == {"sandboxA": ("TIMED_OUT", "no results before the deadline"), "sandboxB": ("REPORTED", None)}


def test_executions_are_listed_in_the_order_they_were_made(execution):
    session, diagnosis_id, _, _ = execution
    create_execution(session, diagnosis_id, "baseline", DEADLINE)

    assert [e.variant_id for e in list_executions(session, diagnosis_id)] == ["sandboxA", "baseline"]


def test_the_database_refuses_a_reported_execution_without_results(execution):
    session, _, execution_id, _ = execution

    with pytest.raises(IntegrityError):
        session.execute(text("UPDATE sandbox_executions SET status = 'REPORTED' WHERE id = :id"), {"id": execution_id})
        session.flush()


def test_an_unknown_variant_is_refused(execution):
    session, diagnosis_id, _, _ = execution

    with pytest.raises(ValueError):
        create_execution(session, diagnosis_id, "sandboxC", DEADLINE)


def test_a_reported_execution_s_row_matches_what_was_listed(execution):
    session, diagnosis_id, execution_id, token = execution
    record_results(session, execution_id, token, RUNS, now=NOW)

    row = session.scalar(select(SandboxExecutionRecord).where(SandboxExecutionRecord.diagnosis_id == diagnosis_id))

    assert (row.status, row.results) == ("REPORTED", RUNS)
