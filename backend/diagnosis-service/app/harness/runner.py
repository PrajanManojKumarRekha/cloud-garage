"""The harness's job: wait for the service, warm it up, measure each run, and report every run exactly once.

Every seed produces one BenchmarkResult (contracts/benchmark-result.schema.json), ok or errored, so the
diagnosis service always learns what happened to each run. Results are posted together in one request.
"""

import json
import logging
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from app.harness.k6 import K6Outcome, K6Run
from app.harness.metrics import MissingFigure, NoRequests, correctness, summary_to_metrics
from app.harness.schedule import request_schedule
from app.harness.settings import HarnessSettings

logger = logging.getLogger(__name__)

HEALTH_POLL_SECONDS = 1
POST_ATTEMPTS = 3
MAX_ERROR_CHARS = 2000
NO_REQUESTS = "no request completed during the run"


def unhealthy_message(seconds: int) -> str:
    return f"service did not become healthy within {seconds} s"


UNHEALTHY = unhealthy_message(120)

Clock = Callable[[], datetime]
Sleep = Callable[[float], None]


def _utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _result(settings: HarnessSettings, number: int, seed: int, started: datetime, finished: datetime) -> dict:
    return {"variantId": settings.variant_id, "runNumber": number, "seed": seed, "source": "sandbox",
            "startedAt": _utc(started), "finishedAt": _utc(finished)}


def _errored(settings, number, seed, started, finished, message: str) -> dict:
    return {**_result(settings, number, seed, started, finished), "outcome": "errored",
            "errorMessage": message[:MAX_ERROR_CHARS]}


def wait_for_health(url: str, status: Callable[[str], int | None], clock: Clock, sleep: Sleep, seconds: int) -> bool:
    """Poll `url` until it answers 2xx, for at most `seconds`."""
    deadline = clock() + timedelta(seconds=seconds)
    while True:
        code = status(url)
        if code is not None and 200 <= code < 300:
            return True
        if clock() >= deadline:
            return False
        sleep(HEALTH_POLL_SECONDS)


def _measure(settings: HarnessSettings, outcome: K6Outcome) -> dict:
    """The ok part of a result, or an errorMessage when the run cannot be measured."""
    if outcome.exit_code != 0 or outcome.summary is None:
        tail = f": {outcome.output_tail}" if outcome.output_tail else ""
        return {"errorMessage": f"load test failed (k6 exit {outcome.exit_code}){tail}"}
    try:
        metrics = summary_to_metrics(outcome.summary, settings.metrics)
        checks = correctness(settings.gate, outcome.summary, settings.tests_exit_code)
    except NoRequests:
        return {"errorMessage": NO_REQUESTS}
    except MissingFigure as missing:
        return {"errorMessage": str(missing)}
    return {"metrics": metrics, "correctness": checks}


def run_benchmark(
    settings: HarnessSettings,
    k6: Callable[[K6Run], K6Outcome],
    status: Callable[[str], int | None],
    clock: Clock,
    sleep: Sleep,
) -> list[dict]:
    """One BenchmarkResult per seed, in run order."""
    health_url = settings.target_url.rstrip("/") + settings.health_path
    if not wait_for_health(health_url, status, clock, sleep, settings.health_timeout_seconds):
        now = clock()
        message = unhealthy_message(settings.health_timeout_seconds)
        return [_errored(settings, number, seed, now, now, message)
                for number, seed in enumerate(settings.seeds, start=1)]
    if settings.warmup_seconds:
        k6(K6Run(settings.warmup_seconds, settings.virtual_users, request_schedule(settings.requests, settings.seeds[0])))
    results = []
    for number, seed in enumerate(settings.seeds, start=1):
        started = clock()
        outcome = k6(K6Run(settings.duration_seconds, settings.virtual_users,
                           request_schedule(settings.requests, seed)))
        finished = clock()
        measured = _measure(settings, outcome)
        if "errorMessage" in measured:
            results.append(_errored(settings, number, seed, started, finished, measured["errorMessage"]))
        else:
            results.append({**_result(settings, number, seed, started, finished), "outcome": "ok", **measured})
    return results


def post_results(
    url: str, token: str, results: list[dict], post: Callable[[str, dict, bytes], int | None], sleep: Sleep,
) -> bool:
    """Send all runs in one request. Retries only what may succeed later (no answer or 5xx); never logs the token."""
    body = json.dumps({"results": results}).encode("utf-8")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    for attempt in range(POST_ATTEMPTS):
        code = post(url, headers, body)
        if code is not None and 200 <= code < 300:
            logger.info("Posted %d run results", len(results))
            return True
        if code is not None and code < 500:
            logger.warning("The diagnosis service refused the results (HTTP %d)", code)
            return False
        if attempt < POST_ATTEMPTS - 1:
            sleep(2 ** attempt)
    logger.warning("The results could not be posted after %d attempts", POST_ATTEMPTS)
    return False
