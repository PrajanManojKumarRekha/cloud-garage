"""Weighted score and Pareto membership of the scored variants."""

import copy

import pytest

from app.scoring.ranking import score_and_rank
from scoring_fixtures import make_spec


def scored(variant_id: str, **medians) -> dict:
    return {"variantId": variant_id, "disposition": "scored", "runCount": 3,
            "metrics": {name: {"median": value, "variance": 0} for name, value in medians.items()}}


def two_metric_spec(**weights) -> dict:
    return make_spec(metrics=["latencyP95", "throughput"], weights=weights or {"latencyP95": 3, "throughput": 1},
                     constraints=[])


def by_id(summaries) -> dict:
    return {summary["variantId"]: summary for summary in summaries}


def test_trade_off_scores_use_normalised_weights():
    result = by_id(score_and_rank(two_metric_spec(), [
        scored("sandboxA", latencyP95=200, throughput=100),
        scored("sandboxB", latencyP95=400, throughput=200),
    ]))

    assert result["sandboxA"]["score"] == pytest.approx(0.75)
    assert result["sandboxB"]["score"] == pytest.approx(0.25)
    assert result["sandboxA"]["inParetoSet"] is True
    assert result["sandboxB"]["inParetoSet"] is True


def test_a_middle_value_scores_in_proportion():
    result = by_id(score_and_rank(two_metric_spec(latencyP95=1), [
        scored("baseline", latencyP95=400, throughput=100),
        scored("sandboxA", latencyP95=200, throughput=100),
        scored("solo", latencyP95=300, throughput=100),
    ]))

    assert result["solo"]["score"] == pytest.approx(0.5)


def test_weights_are_normalised_by_their_sum():
    summaries = [scored("sandboxA", latencyP95=200, throughput=100), scored("sandboxB", latencyP95=400, throughput=200)]

    small = score_and_rank(two_metric_spec(latencyP95=3, throughput=1), summaries)
    large = score_and_rank(two_metric_spec(latencyP95=6, throughput=2), summaries)

    assert [s["score"] for s in small] == pytest.approx([s["score"] for s in large])


def test_throughput_is_higher_is_better():
    result = by_id(score_and_rank(two_metric_spec(throughput=1), [
        scored("sandboxA", latencyP95=300, throughput=250),
        scored("sandboxB", latencyP95=300, throughput=100),
    ]))

    assert result["sandboxA"]["score"] == pytest.approx(1.0)
    assert result["sandboxB"]["score"] == pytest.approx(0.0)
    assert result["sandboxB"]["inParetoSet"] is False


def test_a_dominated_variant_is_off_the_pareto_set():
    result = by_id(score_and_rank(two_metric_spec(), [
        scored("sandboxA", latencyP95=200, throughput=200),
        scored("solo", latencyP95=300, throughput=150),
    ]))

    assert result["sandboxA"]["inParetoSet"] is True
    assert result["solo"]["inParetoSet"] is False


def test_equal_on_one_metric_and_worse_on_another_is_dominated():
    result = by_id(score_and_rank(two_metric_spec(), [
        scored("sandboxA", latencyP95=200, throughput=200),
        scored("solo", latencyP95=200, throughput=150),
    ]))

    assert result["solo"]["inParetoSet"] is False


def test_pareto_uses_every_spec_metric_not_only_weighted_ones():
    spec = make_spec(metrics=["latencyP95", "throughput"], weights={"latencyP95": 1}, constraints=[])

    result = by_id(score_and_rank(spec, [
        scored("sandboxA", latencyP95=200, throughput=100),
        scored("sandboxB", latencyP95=250, throughput=300),
    ]))

    assert result["sandboxB"]["inParetoSet"] is True


def test_identical_variants_do_not_divide_by_zero():
    result = score_and_rank(two_metric_spec(), [
        scored("sandboxA", latencyP95=200, throughput=100),
        scored("solo", latencyP95=200, throughput=100),
    ])

    assert [s["score"] for s in result] == [1.0, 1.0]
    assert [s["inParetoSet"] for s in result] == [True, True]


def test_a_single_scored_variant_scores_one():
    result = score_and_rank(two_metric_spec(), [scored("baseline", latencyP95=480, throughput=90)])

    assert result[0]["score"] == 1.0
    assert result[0]["inParetoSet"] is True


def test_unscored_variants_pass_through_untouched():
    failed = {"variantId": "sandboxB", "disposition": "failedCorrectness", "runCount": 3, "failedChecks": ["testsPass"]}

    result = score_and_rank(two_metric_spec(), [failed, scored("sandboxA", latencyP95=200, throughput=100)])

    assert result[0] == failed
    assert result[1]["score"] == 1.0


def test_unscored_variants_do_not_affect_the_scored_ones():
    violated = {"variantId": "solo", "disposition": "violatedConstraint", "runCount": 3,
                "violatedConstraints": [{"metric": "errorRate", "operator": "lt", "threshold": 0.01, "observed": 0.05}],
                "metrics": {"latencyP95": {"median": 50, "variance": 0}, "throughput": {"median": 999, "variance": 0}}}

    result = by_id(score_and_rank(two_metric_spec(), [
        violated,
        scored("sandboxA", latencyP95=200, throughput=100),
        scored("sandboxB", latencyP95=400, throughput=200),
    ]))

    assert result["sandboxA"]["score"] == pytest.approx(0.75)
    assert result["sandboxA"]["inParetoSet"] is True
    assert "score" not in result["solo"]


def test_order_is_kept_and_inputs_are_not_mutated():
    summaries = [scored("solo", latencyP95=300, throughput=100),
                 {"variantId": "sandboxB", "disposition": "insufficientRuns", "runCount": 1},
                 scored("baseline", latencyP95=400, throughput=90)]
    before = copy.deepcopy(summaries)

    result = score_and_rank(two_metric_spec(), summaries)

    assert summaries == before
    assert [s["variantId"] for s in result] == ["solo", "sandboxB", "baseline"]
    assert all(out is not original for out, original in zip(result, summaries))
