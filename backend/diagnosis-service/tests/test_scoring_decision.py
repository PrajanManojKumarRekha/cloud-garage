"""Winner, tie or no valid variant, decided on the primary metric and its noise."""

from app.scoring.decision import decide
from scoring_fixtures import make_spec


def summary(variant_id: str, median: float, variance: float = 0, disposition: str = "scored",
            metric: str = "latencyP95", score: float = 0.5) -> dict:
    data = {"variantId": variant_id, "disposition": disposition, "runCount": 3,
            "metrics": {metric: {"median": median, "variance": variance}}}
    if disposition == "scored":
        data.update(score=score, inParetoSet=True)
    return data


def test_clear_winner():
    decision, explanation = decide(make_spec(), [
        summary("baseline", 480, 156.25), summary("sandboxA", 210, 56.25),
        summary("sandboxB", 265, 49), summary("solo", 330, 42.25),
    ])

    assert decision == {"result": "winner", "variantIds": ["sandboxA"]}
    assert "sandboxA" in explanation and "latencyP95" in explanation


def test_winner_explanation_names_the_runner_up_and_the_noise():
    _, explanation = decide(make_spec(), [summary("sandboxA", 210, 56.25), summary("sandboxB", 265, 49)])

    assert explanation == ("sandboxA wins on latencyP95: median 210 against sandboxB 265, "
                           "a gap larger than the run-to-run spread (7.5).")


def test_gap_inside_the_noise_is_a_tie():
    decision, explanation = decide(make_spec(), [
        summary("baseline", 480), summary("sandboxA", 210, 400), summary("solo", 225, 25),
    ])

    assert decision == {"result": "tie", "variantIds": ["sandboxA", "solo"]}
    assert "sandboxA" in explanation and "solo" in explanation and "latencyP95" in explanation


def test_gap_exactly_equal_to_the_noise_is_a_tie():
    decision, _ = decide(make_spec(), [summary("sandboxA", 210, 400), summary("solo", 230, 0)])

    assert decision == {"result": "tie", "variantIds": ["sandboxA", "solo"]}


def test_gap_just_over_the_noise_is_a_winner():
    decision, _ = decide(make_spec(), [summary("sandboxA", 210, 400), summary("solo", 230.5, 0)])

    assert decision == {"result": "winner", "variantIds": ["sandboxA"]}


def test_noise_uses_the_larger_spread_of_the_two():
    decision, _ = decide(make_spec(), [summary("sandboxA", 210, 0), summary("solo", 225, 400)])

    assert decision == {"result": "tie", "variantIds": ["sandboxA", "solo"]}


def test_identical_variants_tie():
    decision, _ = decide(make_spec(), [summary(name, 300) for name in ("baseline", "sandboxA", "sandboxB", "solo")])

    assert decision == {"result": "tie", "variantIds": ["baseline", "sandboxA", "sandboxB", "solo"]}


def test_zero_variance_best_is_beaten_by_any_gap():
    decision, _ = decide(make_spec(), [summary("sandboxA", 210), summary("sandboxB", 210.5)])

    assert decision == {"result": "winner", "variantIds": ["sandboxA"]}


def test_nothing_scored_is_no_valid_variant():
    decision, explanation = decide(make_spec(), [
        {"variantId": "baseline", "disposition": "insufficientRuns", "runCount": 0},
        {"variantId": "sandboxA", "disposition": "failedCorrectness", "runCount": 3, "failedChecks": ["testsPass"]},
    ])

    assert decision == {"result": "noValidVariant", "variantIds": []}
    assert "No variant could be scored" in explanation


def test_only_the_baseline_scored_wins_and_says_so():
    decision, explanation = decide(make_spec(), [
        summary("baseline", 480),
        {"variantId": "sandboxA", "disposition": "failedCorrectness", "runCount": 3, "failedChecks": ["testsPass"]},
    ])

    assert decision == {"result": "winner", "variantIds": ["baseline"]}
    assert "no change beat the baseline" in explanation.lower()


def test_baseline_beating_the_changes_says_so():
    _, explanation = decide(make_spec(), [summary("baseline", 200), summary("sandboxA", 400)])

    assert "no change beat the baseline" in explanation.lower()


def test_a_single_scored_variant_wins_alone():
    decision, explanation = decide(make_spec(), [summary("solo", 330)])

    assert decision == {"result": "winner", "variantIds": ["solo"]}
    assert "only variant that could be scored" in explanation


def test_higher_is_better_primary_metric():
    spec = make_spec(primaryMetric={"metric": "throughput", "direction": "max"})

    decision, _ = decide(spec, [summary("sandboxA", 150, metric="throughput"),
                                summary("sandboxB", 210, metric="throughput")])

    assert decision == {"result": "winner", "variantIds": ["sandboxB"]}


def test_unscored_variants_never_win():
    decision, _ = decide(make_spec(), [
        summary("solo", 50, disposition="violatedConstraint"), summary("sandboxA", 210), summary("sandboxB", 300),
    ])

    assert decision == {"result": "winner", "variantIds": ["sandboxA"]}


def test_weights_do_not_change_the_decision():
    low = decide(make_spec(), [summary("sandboxA", 210, score=0.1), summary("sandboxB", 300, score=0.9)])
    high = decide(make_spec(), [summary("sandboxA", 210, score=0.9), summary("sandboxB", 300, score=0.1)])

    assert low[0] == high[0] == {"result": "winner", "variantIds": ["sandboxA"]}


def test_variant_ids_follow_the_fixed_order_whatever_the_input_order():
    decision, _ = decide(make_spec(), [summary("solo", 300), summary("baseline", 300)])

    assert decision["variantIds"] == ["baseline", "solo"]


def test_explanations_stay_within_the_contract_limit():
    for summaries in ([summary("sandboxA", 210)], [summary(n, 300) for n in ("baseline", "sandboxA", "sandboxB", "solo")],
                      []):
        _, explanation = decide(make_spec(), summaries)
        assert 1 <= len(explanation) <= 2000
