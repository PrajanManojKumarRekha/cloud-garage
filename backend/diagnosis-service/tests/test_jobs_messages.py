"""The job message a queue (in-process now, Service Bus later) carries: which job, for which diagnosis, of which kind."""

from uuid import UUID

import pytest

from app.jobs.messages import InvalidJobMessage, JobMessage
from app.spec.contracts import load_validator

JOB_ID = UUID("11111111-1111-4111-8111-111111111111")
DIAGNOSIS_ID = UUID("22222222-2222-4222-8222-222222222222")


def test_to_dict_matches_the_contract():
    data = JobMessage(JOB_ID, DIAGNOSIS_ID, "draftSpec").to_dict()

    assert data == {"jobId": str(JOB_ID), "diagnosisId": str(DIAGNOSIS_ID), "kind": "draftSpec"}
    assert list(load_validator("diagnosis-job.schema.json").iter_errors(data)) == []


@pytest.mark.parametrize("kind", ["draftSpec", "runExperiment"])
def test_round_trip(kind):
    message = JobMessage(JOB_ID, DIAGNOSIS_ID, kind)

    assert JobMessage.from_dict(message.to_dict()) == message


def test_from_dict_reports_every_problem():
    with pytest.raises(InvalidJobMessage) as caught:
        JobMessage.from_dict({"jobId": "not-a-uuid", "kind": "rerunEverything", "extra": 1})

    assert [(p.path, p.message) for p in caught.value.problems] == [
        ("diagnosisId", "'diagnosisId' is a required property"),
        ("extra", "'extra' is not an allowed property"),
        ("jobId", "must match the pattern for a UUID"),
        ("kind", "'rerunEverything' is not one of: draftSpec, runExperiment"),
    ]
    assert str(caught.value).startswith("Invalid job message. Problems:\n- diagnosisId:")


def test_from_dict_refuses_a_non_object():
    with pytest.raises(InvalidJobMessage) as caught:
        JobMessage.from_dict(["draftSpec"])

    assert [(p.path, p.message) for p in caught.value.problems] == [("(root)", "must be an object")]


def test_an_unknown_kind_cannot_be_built_in_code_either():
    with pytest.raises(ValueError):
        JobMessage(JOB_ID, DIAGNOSIS_ID, "rerunEverything")


def test_uuids_are_read_back_as_uuids():
    message = JobMessage.from_dict({"jobId": str(JOB_ID).upper(), "diagnosisId": str(DIAGNOSIS_ID), "kind": "runExperiment"})

    assert message.job_id == JOB_ID
    assert isinstance(message.diagnosis_id, UUID)
