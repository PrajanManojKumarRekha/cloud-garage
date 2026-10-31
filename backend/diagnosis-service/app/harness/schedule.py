"""The order in which a run sends the target's requests, decided by the run's seed alone.

Run N of every variant uses the same seed, so every variant receives exactly the same traffic. The schedule is
computed here in Python and written to a file; the k6 script only walks it, so it can be tested without k6.
"""

import random

SCHEDULE_LENGTH = 10_000


def request_schedule(requests: list[dict], seed: int, length: int = SCHEDULE_LENGTH) -> list[int]:
    """Indexes into `requests`, picked by weight (default 1) with a generator seeded by `seed`."""
    weights = [request.get("weight", 1) for request in requests]
    return random.Random(seed).choices(range(len(requests)), weights=weights, k=length)
