"""Validation of a recommendation list against the shared contract and the project."""

import copy

import pytest

from app.recommendations import Component, ProjectContext, validate_recommendation_list

COMPONENT_A = "11111111-1111-4111-8111-111111111111"
COMPONENT_B = "22222222-2222-4222-8222-222222222222"
UNKNOWN_COMPONENT = "99999999-9999-4999-8999-999999999999"

PROJECT = ProjectContext(
    goal="make checkout faster",
    repo_summary="A small shop.",
    files=[],
    components=[Component(id=COMPONENT_A, name="checkout-db"), Component(id=COMPONENT_B, name="cart-api")],
)

MEASURED = ["latencyP95", "errorRate"]
METRIC_LIST = "latencyP50, latencyP95, latencyP99, throughput, errorRate"
BOTTLENECK_TYPES = "database, cpu, memory, network, diskIo, concurrency, externalDependency, other"
STRATEGIES = "caching, async, scaling, pooling, batching, indexing, other"
RANK_RULE = "each rank from 1 to 5 must be used once"


def recommendation(rank: int, component_id: str = COMPONENT_A, synergies=(), conflicts=()) -> dict:
    return {
        "rank": rank,
        "title": f"Fix number {rank}",
        "bottleneck": {"type": "database", "componentId": component_id},
        "rationale": "Queries run one at a time and the pool is exhausted.",
        "proposedChange": "Share a connection pool across requests.",
        "strategy": "pooling",
        "expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 25},
        "synergiesWith": list(synergies),
        "conflictsWith": list(conflicts),
        "evidence": [],
    }


def valid_list() -> dict:
    return {
        "recommendations": [
            recommendation(1, COMPONENT_A, synergies=[2]),
            recommendation(2, COMPONENT_B, synergies=[1]),
            recommendation(3, COMPONENT_A, conflicts=[4]),
            recommendation(4, COMPONENT_B, conflicts=[3]),
            recommendation(5, COMPONENT_A),
        ]
    }


def problems_for(raw) -> list[tuple[str, str]]:
    found = validate_recommendation_list(raw, PROJECT, measured_metrics=MEASURED)
    return [(problem.path, problem.message) for problem in found]


def with_first(**changes) -> dict:
    raw = valid_list()
    raw["recommendations"][0].update(changes)
    return raw


def test_valid_list_has_no_problems():
    assert problems_for(valid_list()) == []


def test_ranks_may_arrive_in_any_order():
    raw = valid_list()
    raw["recommendations"].reverse()

    assert problems_for(raw) == []


def test_component_ids_match_whatever_the_letter_case():
    lower = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    project = ProjectContext(goal="g", repo_summary="s", files=[], components=[Component(id=lower, name="x")])
    raw = valid_list()
    for item in raw["recommendations"]:
        item["bottleneck"]["componentId"] = lower.upper()

    assert validate_recommendation_list(raw, project, measured_metrics=MEASURED) == []


ITEM_PROBLEMS = [
    ({"title": ""}, "title", "must not be empty"),
    ({"title": "x" * 121}, "title", "must be at most 120 characters"),
    ({"rationale": ""}, "rationale", "must not be empty"),
    ({"proposedChange": "x" * 2001}, "proposedChange", "must be at most 2000 characters"),
    ({"strategy": "magic"}, "strategy", f"'magic' is not one of: {STRATEGIES}"),
    ({"rank": 6}, "rank", "must be at most 5 (got 6)"),
    ({"rank": 0}, "rank", "must be at least 1 (got 0)"),
    ({"rank": "first"}, "rank", "must be an integer (got 'first')"),
    (
        {"bottleneck": {"type": "gpu", "componentId": COMPONENT_A}},
        "bottleneck.type",
        f"'gpu' is not one of: {BOTTLENECK_TYPES}",
    ),
    (
        {"bottleneck": {"type": "database", "componentId": "not-a-uuid"}},
        "bottleneck.componentId",
        "must be a UUID (got 'not-a-uuid')",
    ),
    (
        {"expectedGain": {"metric": "latency", "estimatedImprovementPercent": 25}},
        "expectedGain.metric",
        f"'latency' is not one of: {METRIC_LIST}",
    ),
    (
        {"expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": 0}},
        "expectedGain.estimatedImprovementPercent",
        "must be greater than 0 (got 0)",
    ),
    (
        {"expectedGain": {"metric": "latencyP95", "estimatedImprovementPercent": "a lot"}},
        "expectedGain.estimatedImprovementPercent",
        "must be a number (got 'a lot')",
    ),
    ({"synergiesWith": [2, 2]}, "synergiesWith", "must not contain duplicates"),
    ({"synergiesWith": [6]}, "synergiesWith[0]", "must be at most 5 (got 6)"),
    ({"conflictsWith": "3"}, "conflictsWith", "must be a list (got '3')"),
]


@pytest.mark.parametrize(("changes", "path", "message"), ITEM_PROBLEMS)
def test_a_bad_field_is_reported_at_its_own_path(changes, path, message):
    found = problems_for(with_first(**changes))

    assert (f"recommendations[0].{path}", message) in found


def test_a_missing_field_is_named():
    raw = valid_list()
    del raw["recommendations"][0]["strategy"]

    assert problems_for(raw) == [("recommendations[0].strategy", "'strategy' is a required property")]


def test_an_extra_field_is_named():
    raw = with_first(id="abc")

    assert problems_for(raw) == [("recommendations[0].id", "'id' is not an allowed property")]


def test_an_extra_top_level_field_is_named():
    raw = valid_list()
    raw["notes"] = "hello"

    assert problems_for(raw) == [("notes", "'notes' is not an allowed property")]


def test_missing_recommendations_is_named():
    assert problems_for({}) == [("recommendations", "'recommendations' is a required property")]


def test_four_recommendations_are_too_few_and_name_the_missing_rank():
    raw = valid_list()
    del raw["recommendations"][4]

    assert problems_for(raw) == [
        ("recommendations", "must have at least 5 items"),
        ("recommendations", f"rank 5 is missing; {RANK_RULE}"),
    ]


def test_six_recommendations_are_too_many():
    raw = valid_list()
    raw["recommendations"].append(recommendation(5))

    assert problems_for(raw) == [
        ("recommendations", "must have at most 5 items"),
        ("recommendations", f"rank 5 is used 2 times; {RANK_RULE}"),
    ]


def test_a_repeated_rank_is_named_with_the_rank_it_displaced():
    raw = valid_list()
    raw["recommendations"][4]["rank"] = 1

    assert problems_for(raw) == [
        ("recommendations", f"rank 1 is used 2 times; {RANK_RULE}"),
        ("recommendations", f"rank 5 is missing; {RANK_RULE}"),
    ]


def test_a_component_outside_the_project_is_rejected():
    raw = valid_list()
    raw["recommendations"][2]["bottleneck"]["componentId"] = UNKNOWN_COMPONENT

    assert problems_for(raw) == [
        ("recommendations[2].bottleneck.componentId", f"'{UNKNOWN_COMPONENT}' is not a component of this project")
    ]


def test_a_malformed_component_id_gets_one_line_not_two():
    found = problems_for(with_first(bottleneck={"type": "database", "componentId": "nope"}))

    assert found == [("recommendations[0].bottleneck.componentId", "must be a UUID (got 'nope')")]


def test_a_recommendation_cannot_be_its_own_synergy():
    raw = valid_list()
    raw["recommendations"][0]["synergiesWith"] = [1]

    assert ("recommendations[0].synergiesWith", "must not include its own rank (1)") in problems_for(raw)


def test_a_recommendation_cannot_conflict_with_itself():
    raw = valid_list()
    raw["recommendations"][2]["conflictsWith"] = [3]

    assert problems_for(raw) == [("recommendations[2].conflictsWith", "must not include its own rank (3)")]


def test_a_rank_cannot_be_both_synergy_and_conflict():
    raw = valid_list()
    raw["recommendations"][0]["conflictsWith"] = [2]

    assert problems_for(raw) == [
        ("recommendations[0].conflictsWith", "rank 2 is also in synergiesWith; a rank cannot be both")
    ]


def test_every_problem_is_reported_in_path_order():
    raw = valid_list()
    raw["recommendations"][3]["strategy"] = "magic"
    raw["recommendations"][0]["bottleneck"]["componentId"] = UNKNOWN_COMPONENT
    raw["recommendations"][1]["synergiesWith"] = [2]

    found = problems_for(raw)

    assert [path for path, _ in found] == [
        "recommendations[0].bottleneck.componentId",
        "recommendations[1].synergiesWith",
        "recommendations[3].strategy",
    ]


def test_validation_does_not_change_the_input():
    raw = valid_list()
    raw["recommendations"][0]["strategy"] = "magic"
    before = copy.deepcopy(raw)

    problems_for(raw)

    assert raw == before


@pytest.mark.parametrize(
    "raw",
    [
        [],
        "text",
        None,
        {"recommendations": "none"},
        {"recommendations": None},
        {"recommendations": [1, 2, 3, 4, 5]},
        {"recommendations": [{"rank": True}] * 5},
        {"recommendations": [{"rank": 1, "bottleneck": "db", "synergiesWith": "x", "conflictsWith": 2}] * 5},
        {"recommendations": [{"rank": 1, "expectedGain": 5}] * 5},
        {"recommendations": [{"rank": 1, "expectedGain": {"metric": ["latencyP95"]}}] * 5},
    ],
)
def test_malformed_input_is_reported_rather_than_crashing(raw):
    assert problems_for(raw)


def test_a_root_that_is_not_an_object_is_named():
    assert problems_for([]) == [("(root)", "must be an object")]


def test_recommendations_that_is_not_a_list_is_named():
    assert problems_for({"recommendations": "none"}) == [("recommendations", "must be a list (got 'none')")]


# --- the metrics the spec measures ---------------------------------------------------------------


def test_measured_metrics_must_be_given():
    with pytest.raises(TypeError):
        validate_recommendation_list(valid_list(), PROJECT)


def test_a_real_metric_the_spec_does_not_measure_is_rejected():
    raw = valid_list()
    raw["recommendations"][2]["expectedGain"]["metric"] = "throughput"

    assert problems_for(raw) == [
        (
            "recommendations[2].expectedGain.metric",
            "'throughput' is not one of the measured metrics (latencyP95, errorRate)",
        )
    ]


def test_every_recommendation_with_an_unmeasured_metric_is_named():
    raw = valid_list()
    for index in (0, 4):
        raw["recommendations"][index]["expectedGain"]["metric"] = "latencyP99"

    paths = [path for path, _ in problems_for(raw)]

    assert paths == ["recommendations[0].expectedGain.metric", "recommendations[4].expectedGain.metric"]


def test_a_name_that_is_not_a_metric_gets_only_the_schemas_line():
    raw = with_first(expectedGain={"metric": "latency", "estimatedImprovementPercent": 25})

    assert problems_for(raw) == [("recommendations[0].expectedGain.metric", f"'latency' is not one of: {METRIC_LIST}")]


def test_measured_metrics_can_be_any_sequence_and_each_one_is_allowed():
    raw = valid_list()
    raw["recommendations"][1]["expectedGain"]["metric"] = "errorRate"

    assert validate_recommendation_list(raw, PROJECT, measured_metrics=("latencyP95", "errorRate")) == []


def test_a_spec_that_measures_one_other_metric_rejects_all_five():
    found = validate_recommendation_list(valid_list(), PROJECT, measured_metrics=["throughput"])

    assert len(found) == 5
    assert all(problem.message.endswith("(throughput)") for problem in found)
