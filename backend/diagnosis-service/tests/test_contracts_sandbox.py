"""Contracts for real benchmarking: how to run the user's service, the code edits per recommendation,
and how measured or skipped variants are reported."""

import copy

import pytest
from jsonschema import ValidationError

from app.spec.contracts import load_validator

TARGET = load_validator("sandbox-target.schema.json")
PATCH = load_validator("recommendation-patch.schema.json")
RUN = load_validator("benchmark-result.schema.json")
RESULT = load_validator("diagnosis-result.schema.json")

REPO = "33333333-3333-4333-8333-333333333333"
MINIMAL_TARGET = {
    "repositoryId": REPO, "port": 8000, "healthPath": "/health",
    "requests": [{"method": "GET", "path": "/orders", "expectStatus": 200}],
}
FULL_TARGET = {
    "repositoryId": REPO, "ref": "main", "contextPath": "services/orders", "dockerfile": "docker/Dockerfile",
    "port": 8000, "healthPath": "/health", "env": {"DATABASE_URL": "postgresql://app:app@db:5432/orders"},
    "testCommand": ["pytest", "-q"], "seedCommand": ["python", "-m", "app.seed"],
    "dependencies": [{"name": "db", "image": "postgres:16", "port": 5432,
                      "env": {"POSTGRES_PASSWORD": "app", "POSTGRES_USER": "app"}}],
    "requests": [
        {"method": "GET", "path": "/orders?page=1", "weight": 3, "expectStatus": 200},
        {"method": "POST", "path": "/orders", "weight": 1, "expectStatus": 201,
         "body": {"customerId": 7, "items": [1, 2]}, "headers": {"Content-Type": "application/json"}},
    ],
}


def changed(base: dict, edit) -> dict:
    raw = copy.deepcopy(base)
    edit(raw)
    return raw


# --- sandbox target ----------------------------------------------------------------------------


@pytest.mark.parametrize("target", [MINIMAL_TARGET, FULL_TARGET], ids=["minimal", "full"])
def test_a_runnable_service_description_is_valid(target):
    TARGET.validate(target)


def test_a_target_can_identify_its_component():
    TARGET.validate(dict(MINIMAL_TARGET, componentId="11111111-1111-4111-8111-111111111111"))


@pytest.mark.parametrize("value", ["not-a-uuid", "", None, 123])
def test_component_id_must_be_a_uuid(value):
    with pytest.raises(ValidationError):
        TARGET.validate(dict(MINIMAL_TARGET, componentId=value))


def request(n: int) -> dict:
    return {"method": "GET", "path": f"/r{n}", "expectStatus": 200}


@pytest.mark.parametrize("target", [
    changed(MINIMAL_TARGET, lambda t: t.pop("repositoryId")),
    changed(MINIMAL_TARGET, lambda t: t.update(repositoryId="not-a-uuid")),
    changed(MINIMAL_TARGET, lambda t: t.update(port=0)),
    changed(MINIMAL_TARGET, lambda t: t.update(port=70000)),
    changed(MINIMAL_TARGET, lambda t: t.update(healthPath="health")),
    changed(MINIMAL_TARGET, lambda t: t.update(contextPath="../other-repo")),
    changed(MINIMAL_TARGET, lambda t: t.update(dockerfile="/etc/Dockerfile")),
    changed(MINIMAL_TARGET, lambda t: t.update(ref="main; rm -rf /")),
    changed(MINIMAL_TARGET, lambda t: t.update(env={"database_url": "x"})),
    changed(MINIMAL_TARGET, lambda t: t.update(testCommand="pytest -q")),
    changed(MINIMAL_TARGET, lambda t: t.update(seedCommand=[])),
    changed(MINIMAL_TARGET, lambda t: t.update(requests=[])),
    changed(MINIMAL_TARGET, lambda t: t.update(requests=[request(n) for n in range(21)])),
    changed(MINIMAL_TARGET, lambda t: t["requests"][0].update(path="orders")),
    changed(MINIMAL_TARGET, lambda t: t["requests"][0].update(method="TRACE")),
    changed(MINIMAL_TARGET, lambda t: t["requests"][0].update(expectStatus=99)),
    changed(MINIMAL_TARGET, lambda t: t["requests"][0].update(weight=0)),
    changed(MINIMAL_TARGET, lambda t: t["requests"][0].pop("expectStatus")),
    changed(MINIMAL_TARGET, lambda t: t.update(dependencies=[{"name": "db", "image": "postgres"}])),
    changed(MINIMAL_TARGET, lambda t: t.update(dependencies=[{"name": "DB!", "image": "postgres:16"}])),
    changed(MINIMAL_TARGET, lambda t: t.update(dependencies=[{"name": f"d{n}", "image": "redis:7"}
                                                             for n in range(4)])),
    changed(MINIMAL_TARGET, lambda t: t.update(command="make run")),
], ids=["no repository", "repository not a uuid", "port 0", "port too high", "health path not absolute",
        "context outside the repository", "absolute dockerfile", "ref with a shell", "lowercase env name",
        "test command as a shell string", "empty seed command", "no requests", "21 requests",
        "request path not absolute", "unknown method", "status below 100", "weight 0", "no expected status",
        "dependency image without a tag", "bad dependency name", "4 dependencies", "unknown field"])
def test_an_unusable_service_description_is_refused(target):
    with pytest.raises(ValidationError):
        TARGET.validate(target)


def test_a_dependency_image_can_be_pinned_by_digest():
    TARGET.validate(changed(MINIMAL_TARGET, lambda t: t.update(
        dependencies=[{"name": "db", "image": "postgres@sha256:" + "a" * 64}])))


# --- recommendation patch ----------------------------------------------------------------------

REPLACE = {"path": "app/orders.py", "search": "for order in orders:\n", "replace": "for order in batch(orders):\n"}
CREATE = {"path": "migrations/0002_index.sql", "create": "CREATE INDEX ON orders (customer_id);\n"}


def test_a_patch_replaces_exact_text_or_creates_a_file():
    PATCH.validate({"rank": 1, "edits": [REPLACE, CREATE]})


def test_a_replacement_can_delete_the_text():
    PATCH.validate({"rank": 2, "edits": [dict(REPLACE, replace="")]})


@pytest.mark.parametrize("patch", [
    {"rank": 0, "edits": [REPLACE]},
    {"rank": 6, "edits": [REPLACE]},
    {"rank": 1, "edits": []},
    {"rank": 1, "edits": [REPLACE] * 11},
    {"rank": 1, "edits": [dict(REPLACE, path="../outside.py")]},
    {"rank": 1, "edits": [dict(REPLACE, path="/etc/passwd")]},
    {"rank": 1, "edits": [dict(REPLACE, path="app/../../outside.py")]},
    {"rank": 1, "edits": [dict(REPLACE, search="")]},
    {"rank": 1, "edits": [dict(REPLACE, search="x" * 10_001)]},
    {"rank": 1, "edits": [dict(CREATE, create="x" * 20_001)]},
    {"rank": 1, "edits": [dict(REPLACE, create="both")]},
    {"rank": 1, "edits": [{"path": "app/orders.py", "search": "x"}]},
    {"rank": 1, "edits": [REPLACE], "diff": "--- a\n+++ b\n"},
], ids=["rank 0", "rank 6", "no edits", "11 edits", "parent path", "absolute path", "escaping path",
        "empty search", "search too long", "file too long", "replace and create", "no replacement", "unknown field"])
def test_an_unsafe_or_malformed_patch_is_refused(patch):
    with pytest.raises(ValidationError):
        PATCH.validate(patch)


# --- measured runs and results -----------------------------------------------------------------

RUN_OK = {
    "variantId": "baseline", "runNumber": 1, "seed": 0, "source": "sandbox", "outcome": "ok",
    "metrics": {"latencyP95": 120.5}, "correctness": [{"type": "testsPass", "passed": True}],
    "startedAt": "2026-10-30T12:00:00Z", "finishedAt": "2026-10-30T12:00:40Z",
}


def test_a_run_can_come_from_a_sandbox():
    RUN.validate(RUN_OK)


def test_a_run_from_an_unknown_source_is_refused():
    with pytest.raises(ValidationError):
        RUN.validate(dict(RUN_OK, source="laptop"))


def scored(variant: str) -> dict:
    return {"variantId": variant, "disposition": "scored", "runCount": 3,
            "metrics": {"latencyP95": {"median": 100, "variance": 1}}, "score": 1, "inParetoSet": True}


def measured(**solo) -> dict:
    return {
        "specHash": "sha256:" + "a" * 64, "source": "sandbox", "workloadKind": "synthetic", "runsPerVariant": 3,
        "variants": [scored("baseline"), scored("sandboxA"), scored("sandboxB"),
                     {"variantId": "solo", "disposition": "notBenchmarked", "runCount": 0, **solo}],
        "decision": {"result": "winner", "variantIds": ["sandboxA"]},
        "explanation": "sandboxA is fastest.",
    }


@pytest.mark.parametrize("reason", ["patchDidNotApply", "buildFailed", "sandboxFailed"])
def test_a_variant_that_never_ran_says_why(reason):
    RESULT.validate(measured(notBenchmarkedReason=reason))


def test_a_variant_that_failed_the_gate_before_running_still_lists_the_checks():
    RESULT.validate(measured(failedChecks=["testsPass"]))


@pytest.mark.parametrize("raw", [
    measured(),
    measured(notBenchmarkedReason="buildFailed", failedChecks=["testsPass"]),
    measured(notBenchmarkedReason="tooSlow"),
    changed(measured(failedChecks=["testsPass"]),
            lambda r: r["variants"][0].update(notBenchmarkedReason="buildFailed")),
    changed(measured(failedChecks=["testsPass"]), lambda r: r.update(source="laptop")),
], ids=["no reason", "reason and failed checks", "unknown reason", "reason on a scored variant", "unknown source"])
def test_a_skipped_variant_must_give_exactly_one_reason(raw):
    with pytest.raises(ValidationError):
        RESULT.validate(raw)
