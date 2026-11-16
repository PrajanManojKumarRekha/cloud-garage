"""POST /scoring/score: a locked spec and its benchmark runs in, a DiagnosisResult out."""

import copy
import json
import math
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.spec.contracts import load_validator
from app.spec.locking import hash_spec

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "scoring"


def fixture(name: str):
    return json.loads((FIXTURES / name).read_text())


def body(scenario: str = "winner", **overrides) -> dict:
    data = {"lockedSpec": fixture("locked-spec.json"), "runs": fixture(f"runs-{scenario}.json")}
    data.update(overrides)
    return data


async def post(payload, environment: str = "dev"):
    from app.main import create_app

    application = create_app(Settings(environment=environment))
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://test") as client:
        # json.dumps writes NaN and Infinity as a real client can; httpx's json= would refuse them.
        return await client.post("/scoring/score", content=json.dumps(payload),
                                 headers={"Content-Type": "application/json"})


def contract_problems(result: dict) -> list[str]:
    return [error.message for error in load_validator("diagnosis-result.schema.json").iter_errors(result)]


@pytest.mark.asyncio
@pytest.mark.parametrize("scenario, decision", [
    ("winner", {"result": "winner", "variantIds": ["sandboxA"]}),
    ("tie", {"result": "tie", "variantIds": ["sandboxA", "solo"]}),
    ("broken", {"result": "winner", "variantIds": ["sandboxA"]}),
])
async def test_scores_each_sample_scenario(scenario, decision):
    response = await post(body(scenario))

    assert response.status_code == 200
    result = response.json()
    assert result["decision"] == decision
    assert contract_problems(result) == []
    assert result["specHash"] == fixture("locked-spec.json")["specHash"]


@pytest.mark.asyncio
async def test_broken_sample_fails_sandbox_b_on_its_tests():
    result = (await post(body("broken"))).json()

    sandbox_b = next(s for s in result["variants"] if s["variantId"] == "sandboxB")
    assert sandbox_b == {"variantId": "sandboxB", "disposition": "failedCorrectness", "runCount": 3,
                         "failedChecks": ["testsPass"]}


@pytest.mark.asyncio
async def test_pre_run_gate_failures_are_accepted():
    runs = [run for run in fixture("runs-winner.json") if run["variantId"] != "solo"]

    response = await post(body(runs=runs, failedBeforeRun={"solo": ["testsPass"]}))

    assert response.status_code == 200
    solo = next(s for s in response.json()["variants"] if s["variantId"] == "solo")
    assert solo["disposition"] == "notBenchmarked"


@pytest.mark.asyncio
async def test_invalid_runs_list_every_problem():
    runs = fixture("runs-winner.json")
    runs.append(copy.deepcopy(runs[4]))
    del runs[0]["metrics"]["throughput"]

    response = await post(body(runs=runs))

    assert response.status_code == 422
    result = response.json()
    assert result["title"] == "Unprocessable Content"
    assert result["detail"] == "The benchmark runs cannot be scored."
    assert result["errors"] == [
        {"path": "runs[0].metrics", "message": "metric 'throughput' is missing"},
        {"path": "runs[12]", "message": "run 2 of sandboxA appears more than once"},
    ]


@pytest.mark.asyncio
async def test_bad_pre_run_failures_are_422():
    response = await post(body(failedBeforeRun={"nightly": ["testsPass"]}))

    assert response.status_code == 422
    assert response.json()["errors"] == [
        {"path": "failed_before_run.nightly", "message": "'nightly' is not a variant"}]


@pytest.mark.asyncio
async def test_a_spec_changed_after_locking_is_409():
    locked = fixture("locked-spec.json")
    locked["spec"]["runs"] = 5

    response = await post(body(lockedSpec=locked))

    assert response.status_code == 409
    result = response.json()
    assert result["title"] == "Conflict"
    assert result["detail"] == "The locked spec does not match its specHash; it was changed after it was locked."
    assert "errors" not in result


@pytest.mark.asyncio
async def test_a_spec_breaking_its_cross_field_rules_is_422_not_500():
    locked = fixture("locked-spec.json")
    locked["spec"]["weights"] = {"latencyP50": 1}
    locked["specHash"] = hash_spec(locked["spec"])

    response = await post(body(lockedSpec=locked))

    assert response.status_code == 422
    assert response.json()["errors"] == [{
        "path": "lockedSpec.spec.weights.latencyP50",
        "message": "'latencyP50' is not one of the measured metrics (latencyP95, throughput, errorRate)"}]


@pytest.mark.asyncio
async def test_a_metric_that_is_not_finite_is_422_not_a_broken_result():
    runs = fixture("runs-winner.json")
    for run in runs:
        run["metrics"]["latencyP95"] = math.nan

    response = await post(body(runs=runs))

    assert response.status_code == 422
    assert response.json()["errors"][0] == {"path": "runs[0].metrics.latencyP95",
                                             "message": "must be a finite number"}


@pytest.mark.asyncio
async def test_a_seed_too_large_to_hash_is_422_not_500():
    locked = fixture("locked-spec.json")
    locked["spec"]["seed"] = 2**60

    response = await post(body(lockedSpec=locked))

    assert response.status_code == 422
    assert response.json()["errors"] == [{
        "path": "lockedSpec.spec", "message": "has a number that cannot be hashed: not finite, or an integer above 2^53"}]


@pytest.mark.asyncio
async def test_a_malformed_locked_spec_is_422_with_its_problems():
    locked = fixture("locked-spec.json")
    del locked["specHash"]
    locked["spec"]["runs"] = 9

    response = await post(body(lockedSpec=locked))

    assert response.status_code == 422
    result = response.json()
    assert result["detail"] == "The locked spec is not valid."
    assert result["errors"] == [
        {"path": "lockedSpec.spec.runs", "message": "must be at most 5 (got 9)"},
        {"path": "lockedSpec.specHash", "message": "'specHash' is a required property"},
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"runs": []},
    {"lockedSpec": {}, "runs": "none"},
    [],
])
async def test_a_malformed_body_is_422(payload):
    response = await post(payload)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_an_unknown_field_in_an_otherwise_valid_body_is_422():
    response = await post(body(winner="sandboxA"))

    assert response.status_code == 422
    assert response.json()["errors"] == [{"path": "body.winner", "message": "Extra inputs are not permitted"}]


@pytest.mark.asyncio
async def test_missing_contracts_folder_is_503(monkeypatch, tmp_path):
    monkeypatch.setenv("DIAGNOSIS_CONTRACTS_DIR", str(tmp_path / "nowhere"))

    response = await post(body())

    assert response.status_code == 503
    assert "contracts" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_the_endpoint_is_in_the_dev_api_docs():
    from app.main import create_app

    application = create_app(Settings(environment="dev"))
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://test") as client:
        spec = (await client.get("/openapi.json")).json()

    assert "post" in spec["paths"]["/scoring/score"]


@pytest.mark.asyncio
async def test_the_endpoint_works_in_prod_too():
    assert (await post(body(), environment="prod")).status_code == 200


@pytest.mark.asyncio
async def test_same_request_gives_the_same_result():
    assert (await post(body())).json() == (await post(body())).json()


def test_sample_fixtures_are_valid_inputs():
    from app.scoring.runs import check_runs

    locked = fixture("locked-spec.json")
    assert list(load_validator("locked-benchmark-spec.schema.json").iter_errors(locked)) == []
    for scenario in ("winner", "tie", "broken"):
        assert check_runs(locked["spec"], fixture(f"runs-{scenario}.json")) == []
