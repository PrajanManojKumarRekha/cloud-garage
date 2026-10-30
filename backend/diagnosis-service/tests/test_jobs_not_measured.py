"""A runner with no benchmark runner completes diagnoses as "not measured", with no made-up numbers."""

import pytest

from app.jobs import InProcessJobRunner
from app.storage.benchmarks import get_benchmark_runs
from app.storage.recommendations import get_recommendations
from app.storage.results import get_diagnosis_result
from app.storage.variants import get_variants
from test_jobs_runner import (  # noqa: F401  (factory and database are fixtures)
    SPEC_REPLY, Clock, ScriptedClient, confirm, database, enqueue, factory, load, new_diagnosis,
    recommendations_reply,
)

pytestmark = pytest.mark.storage


@pytest.mark.asyncio
async def test_a_diagnosis_with_no_benchmark_completes_as_not_measured(factory):
    diagnosis_id = new_diagnosis(factory)
    clock = Clock()
    runner = InProcessJobRunner(factory[0], ScriptedClient(SPEC_REPLY, recommendations_reply()), None,
                                clock=clock, sleep=clock.sleep)
    await runner.run_until_settled(enqueue(factory, runner, diagnosis_id).job_id)

    state = await runner.run_until_settled(confirm(factory, runner, diagnosis_id).job_id)

    assert state.status == "COMPLETED"
    assert load(factory, diagnosis_id)[0].status == "COMPLETED"
    with factory[0]() as session:
        result = get_diagnosis_result(session, diagnosis_id)
        assert (result["source"], result["decision"]) == ("none", {"result": "notMeasured", "variantIds": []})
        assert get_benchmark_runs(session, diagnosis_id) == []
        assert len(get_recommendations(session, diagnosis_id)["recommendations"]) == 5
        assert len(get_variants(session, diagnosis_id)) == 4
