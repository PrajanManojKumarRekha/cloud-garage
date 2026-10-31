"""The history query on real PostgreSQL: ordering, paging, isolation, goal preview, latest job, top finding."""

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from app.api.schemas import DiagnosisSummary
from app.storage.recommendations import save_recommendations
from app.storage.summaries import GOAL_PREVIEW_CHARS, list_diagnosis_summaries
from test_recommendation_storage import PROJECT, prepare, recommendation_list
from test_storage import database, new_diagnosis, new_job, session  # noqa: F401  (PostgreSQL fixtures)

pytestmark = pytest.mark.storage
BASE = datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc)


def make(session, project, owner, minutes=0, **values):
    values.setdefault("created_at", BASE + timedelta(minutes=minutes))
    return new_diagnosis(session, project_id=project, owner_id=owner, **values)


def rows(session, project, owner, page=0, size=20):
    return list_diagnosis_summaries(session, project, owner, page, size)


def test_an_empty_project_has_no_rows_and_a_total_of_zero(session):
    assert rows(session, uuid4(), uuid4()) == ([], 0)


def test_newest_first_with_ties_broken_by_the_greater_id(session):
    project, owner = uuid4(), uuid4()
    oldest = make(session, project, owner, minutes=0)
    newest = make(session, project, owner, minutes=10)
    tie_a = make(session, project, owner, minutes=5)
    tie_b = make(session, project, owner, minutes=5)
    tied_in_id_order = sorted([tie_a.id, tie_b.id], reverse=True)

    listed, total = rows(session, project, owner)

    assert total == 4
    assert [row["id"] for row in listed] == [newest.id, *tied_in_id_order, oldest.id]


def test_the_same_query_always_gives_the_same_order(session):
    project, owner = uuid4(), uuid4()
    for _ in range(6):
        make(session, project, owner, minutes=1)
    first = [row["id"] for row in rows(session, project, owner)[0]]
    assert [row["id"] for row in rows(session, project, owner)[0]] == first


def test_pages_neither_overlap_nor_skip_and_report_the_total(session):
    project, owner = uuid4(), uuid4()
    made = [make(session, project, owner, minutes=n).id for n in range(5)]

    pages = [rows(session, project, owner, page=n, size=2) for n in range(3)]

    assert [len(listed) for listed, _ in pages] == [2, 2, 1]
    assert {total for _, total in pages} == {5}
    assert [row["id"] for listed, _ in pages for row in listed] == list(reversed(made))
    assert rows(session, project, owner, page=3, size=2) == ([], 5)


def test_other_owners_and_other_projects_are_invisible_and_uncounted(session):
    project, owner = uuid4(), uuid4()
    mine = make(session, project, owner)
    make(session, project, uuid4())
    make(session, uuid4(), owner)

    listed, total = rows(session, project, owner)

    assert (total, [row["id"] for row in listed]) == (1, [mine.id])


def test_the_row_carries_the_diagnosis_fields(session):
    project, owner = uuid4(), uuid4()
    done = BASE + timedelta(minutes=1)
    diagnosis = make(session, project, owner, status="COMPLETED", completed_at=done,
                     request_payload={"goal": "Make checkout faster"})

    row = rows(session, project, owner)[0][0]

    assert (row["id"], row["project_id"], row["status"], row["goal"]) == (
        diagnosis.id, project, "COMPLETED", "Make checkout faster")
    assert (row["created_at"], row["completed_at"]) == (BASE, done)
    assert row["updated_at"] is not None


def test_timestamps_serialize_as_utc_even_when_the_session_is_not(session):
    session.execute(text("SET LOCAL TIME ZONE 'America/Chicago'"))
    project, owner = uuid4(), uuid4()
    make(session, project, owner, status="COMPLETED", completed_at=BASE + timedelta(minutes=1))

    item = DiagnosisSummary(**rows(session, project, owner)[0][0]).model_dump(mode="json")

    assert (item["created_at"], item["completed_at"]) == ("2026-10-28T12:00:00Z", "2026-10-28T12:01:00Z")
    assert item["updated_at"].endswith("Z")


def test_the_goal_preview_is_cut_to_200_characters_not_bytes(session):
    project, owner = uuid4(), uuid4()
    make(session, project, owner, minutes=3, request_payload={"goal": "é" * 2000})
    make(session, project, owner, minutes=2, request_payload={"goal": "x" * GOAL_PREVIEW_CHARS})
    make(session, project, owner, minutes=1, request_payload={"goal": "short"})
    make(session, project, owner, minutes=0, request_payload={"note": "no goal here"})

    goals = [row["goal"] for row in rows(session, project, owner)[0]]

    assert goals == ["é" * 200, "x" * 200, "short", None]


def test_a_diagnosis_without_jobs_has_no_job_status(session):
    project, owner = uuid4(), uuid4()
    make(session, project, owner)
    assert rows(session, project, owner)[0][0]["job_status"] is None


def test_the_latest_job_is_the_one_shown(session):
    project, owner = uuid4(), uuid4()
    diagnosis = make(session, project, owner)
    new_job(session, diagnosis, status="COMPLETED", queued_at=BASE, completed_at=BASE + timedelta(minutes=1))
    new_job(session, diagnosis, status="FAILED", queued_at=BASE + timedelta(minutes=2),
            completed_at=BASE + timedelta(minutes=3))
    new_job(session, diagnosis, status="RETRYING", queued_at=BASE + timedelta(minutes=4),
            next_retry_at=BASE + timedelta(minutes=9))

    assert rows(session, project, owner)[0][0]["job_status"] == "RETRYING"


def test_jobs_queued_at_the_same_moment_are_ordered_by_the_greater_id(session):
    project, owner = uuid4(), uuid4()
    diagnosis = make(session, project, owner)
    ids = [UUID(int=1), UUID(int=2)]
    for job_id, status in zip(ids, ["COMPLETED", "FAILED"]):
        new_job(session, diagnosis, id=job_id, status=status, queued_at=BASE, completed_at=BASE)

    assert rows(session, project, owner)[0][0]["job_status"] == "FAILED"


def test_each_diagnosis_shows_its_own_latest_job(session):
    project, owner = uuid4(), uuid4()
    first = make(session, project, owner, minutes=0)
    second = make(session, project, owner, minutes=1)
    new_job(session, first, status="COMPLETED", queued_at=BASE, completed_at=BASE)
    new_job(session, second, status="RUNNING", queued_at=BASE, started_at=BASE)

    by_id = {row["id"]: row["job_status"] for row in rows(session, project, owner)[0]}

    assert by_id == {first.id: "COMPLETED", second.id: "RUNNING"}


def test_without_recommendations_the_summaries_are_null(session):
    project, owner = uuid4(), uuid4()
    make(session, project, owner)
    row = rows(session, project, owner)[0][0]
    assert (row["top_bottleneck_type"], row["finding_count"]) == (None, None)


def test_the_top_bottleneck_is_the_rank_1_finding_and_the_count_is_all_of_them(session):
    project, owner = uuid4(), uuid4()
    diagnosis, locked = prepare(session)
    diagnosis.project_id, diagnosis.owner_id = project, owner
    session.flush()
    raw = recommendation_list()
    raw["recommendations"][0]["bottleneck"]["type"] = "cpu"
    save_recommendations(session, diagnosis.id, raw, PROJECT, spec_hash=locked.spec_hash)

    row = rows(session, project, owner)[0][0]

    assert (row["top_bottleneck_type"], row["finding_count"]) == ("cpu", 5)


def test_recommendations_of_another_diagnosis_do_not_leak_in(session):
    project, owner = uuid4(), uuid4()
    with_recs, locked = prepare(session)
    with_recs.project_id, with_recs.owner_id = project, owner
    session.flush()
    save_recommendations(session, with_recs.id, recommendation_list(), PROJECT, spec_hash=locked.spec_hash)
    bare = make(session, project, owner, minutes=30)

    by_id = {row["id"]: row for row in rows(session, project, owner)[0]}

    assert by_id[bare.id]["finding_count"] is None
    assert by_id[with_recs.id]["finding_count"] == 5
