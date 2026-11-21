"""The evidence contract, and the rule that says how much stands behind a recommendation. No database."""

import copy

import pytest
from jsonschema import ValidationError

from app.spec.contracts import load_validator
from app.storage.evidence import MIN_GOOD_RUNS, _status

EVIDENCE = load_validator("diagnosis-evidence.schema.json")
COMPONENT = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
OK_RUN = {"runNumber": 1, "seed": 0, "outcome": "ok", "metrics": {"latencyP95": 120.5, "errorRate": 0},
          "correctness": [{"type": "testsPass", "passed": True}, {"type": "maxErrorRate", "passed": True, "observed": 0}],
          "startedAt": "2026-11-20T12:00:00Z", "finishedAt": "2026-11-20T12:00:30Z"}
FAILED_RUN = {"runNumber": 2, "seed": 1, "outcome": "errored", "errorMessage": "the service stopped responding",
              "startedAt": "2026-11-20T12:00:30Z", "finishedAt": "2026-11-20T12:01:00Z"}


def variant(variant_id, ranks, disposition="scored", **extra):
    return {"id": variant_id, "recommendationRanks": ranks, "disposition": disposition, "codeChanges": [],
            "runs": [], **extra}


def sample() -> dict:
    return {
        "measuredWith": {"durationSeconds": 30, "virtualUsers": 4, "runs": 3, "seed": 0, "source": "sandbox"},
        "recorded": {"findings": True, "codeChanges": True},
        "findings": [{"key": "public.orders(customer_id)", "kind": "unindexedForeignKey", "componentId": COMPONENT,
                      "detail": "foreign key (customer_id) -> customers(id) has no index"},
                     {"key": "app/db.py:12", "kind": "queryInLoop", "componentId": None,
                      "detail": "execute() is called inside a loop, once per item"}],
        "recommendations": [{
            "rank": 1, "title": "Index the orders foreign key", "bottleneck": {"type": "database", "componentId": COMPONENT},
            "citedFindings": ["public.orders(customer_id)"],
            "evidenceStatus": {"level": "sufficient", "reason": "Cites 1 finding and was measured in 3 good runs."}}],
        "variants": [
            variant("baseline", [], runs=[OK_RUN, FAILED_RUN]),
            variant("sandboxA", [1], codeChanges=[{"rank": 1, "rebased": False, "files": [
                {"path": "app/db.py", "edits": 1, "linesAdded": 2, "linesRemoved": 1}]}], runs=[OK_RUN]),
            variant("sandboxB", [2], "notBenchmarked", notBenchmarkedReason="patchDidNotApply"),
            variant("solo", [3, 4, 5]),
        ],
    }


def test_a_full_sample_is_valid():
    EVIDENCE.validate(sample())


def test_an_old_diagnosis_with_nothing_recorded_is_valid():
    old = sample()
    old["recorded"] = {"findings": False, "codeChanges": False}
    old["findings"] = []
    for entry in old["variants"]:
        entry["codeChanges"] = []
    EVIDENCE.validate(old)


def edit(change):
    raw = copy.deepcopy(sample())
    change(raw)
    return raw


@pytest.mark.parametrize("raw", [
    edit(lambda r: r.pop("measuredWith")),
    edit(lambda r: r.pop("recorded")),
    edit(lambda r: r.update(extra=1)),
    edit(lambda r: r["measuredWith"].update(runs=2)),
    edit(lambda r: r["measuredWith"].update(source="cloud")),
    edit(lambda r: r["findings"][0].update(kind="slowQuery")),
    edit(lambda r: r["findings"][0].update(code="select 1")),
    edit(lambda r: r["recommendations"][0]["evidenceStatus"].update(level="great")),
    edit(lambda r: r["recommendations"][0].pop("citedFindings")),
    edit(lambda r: r["variants"].pop()),
    edit(lambda r: r["variants"][1].update(disposition="winner")),
    edit(lambda r: r["variants"][2].update(notBenchmarkedReason="outOfMemory")),
    edit(lambda r: r["variants"][1]["codeChanges"][0]["files"][0].update(search="old text")),
    edit(lambda r: r["variants"][1]["codeChanges"][0]["files"][0].update(path="../up.py")),
    edit(lambda r: r["variants"][1]["codeChanges"][0]["files"][0].update(path="/abs.py")),
    edit(lambda r: r["variants"][1]["runs"][0].update(outcome="crashed")),
    edit(lambda r: r["variants"][1]["runs"][0]["metrics"].update(latencyP77=1)),
    edit(lambda r: r["variants"][1]["runs"][0]["correctness"][0].update(passed="yes")),
    edit(lambda r: r["variants"][1]["runs"][0].update(startedAt="yesterday")),
], ids=["no measuredWith", "no recorded", "extra top key", "too few runs", "bad source", "bad kind",
        "finding with code", "bad level", "no citedFindings", "three variants", "bad disposition", "bad reason",
        "file with source text", "dot dot path", "absolute path", "bad outcome", "bad metric", "bad check",
        "bad timestamp"])
def test_anything_off_contract_is_refused(raw):
    with pytest.raises(ValidationError):
        EVIDENCE.validate(raw)


@pytest.mark.parametrize("cited, good_runs, level", [
    (2, MIN_GOOD_RUNS, "sufficient"),
    (1, MIN_GOOD_RUNS + 2, "sufficient"),
    (2, MIN_GOOD_RUNS - 1, "limited"),
    (1, 0, "limited"),
    (0, MIN_GOOD_RUNS, "limited"),
    (0, 5, "limited"),
    (0, MIN_GOOD_RUNS - 1, "none"),
    (0, 0, "none"),
])
def test_how_much_stands_behind_a_recommendation(cited, good_runs, level):
    status = _status(cited, good_runs)

    assert status["level"] == level
    assert 0 < len(status["reason"]) <= 300


def test_the_reason_says_what_is_missing():
    assert "no findings" in _status(0, 3)["reason"]
    assert "good runs" in _status(2, 1)["reason"]
    assert _status(1, 3)["reason"].startswith("Cites 1 finding ")
    assert _status(2, 3)["reason"].startswith("Cites 2 findings ")
