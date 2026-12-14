"""The request order a run sends: decided by the run's seed alone, so run N of every variant sends the same traffic."""

from collections import Counter

from app.harness.schedule import SCHEDULE_LENGTH, request_schedule

GET = {"method": "GET", "path": "/orders", "expectStatus": 200, "weight": 3}
POST = {"method": "POST", "path": "/orders", "expectStatus": 201, "weight": 1}


def test_the_same_seed_always_gives_the_same_schedule():
    assert request_schedule([GET, POST], 7) == request_schedule([GET, POST], 7)


def test_a_different_seed_gives_a_different_schedule():
    assert request_schedule([GET, POST], 7) != request_schedule([GET, POST], 8)


def test_requests_are_picked_in_proportion_to_their_weights():
    counts = Counter(request_schedule([GET, POST], 1))

    assert len(request_schedule([GET, POST], 1)) == SCHEDULE_LENGTH
    assert 0.73 < counts[0] / SCHEDULE_LENGTH < 0.77
    assert counts[0] + counts[1] == SCHEDULE_LENGTH


def test_a_request_without_a_weight_counts_as_weight_1():
    counts = Counter(request_schedule([{k: v for k, v in GET.items() if k != "weight"}, POST], 3, length=4000))

    assert 0.47 < counts[0] / 4000 < 0.53


def test_a_single_request_is_always_picked():
    assert set(request_schedule([GET], 5, length=50)) == {0}
