"""Entry point of the harness image: `python3 -m app.harness`. Exit 0 once the results are posted."""

import logging
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from app.harness.k6 import K6Runner
from app.harness.runner import post_results, run_benchmark
from app.harness.settings import HarnessSettings, SettingsError

HEALTH_TIMEOUT_SECONDS = 5
POST_TIMEOUT_SECONDS = 30
SCRIPT = Path(__file__).with_name("k6_script.js")


def http_status(url: str) -> int | None:
    """The status of a GET, or None when nothing answered."""
    try:
        with urllib.request.urlopen(url, timeout=HEALTH_TIMEOUT_SECONDS) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except (urllib.error.URLError, OSError, ValueError):
        return None


def http_post(url: str, headers: dict, body: bytes) -> int | None:
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=POST_TIMEOUT_SECONDS) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except (urllib.error.URLError, OSError, ValueError):
        return None


def main(env=os.environ) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        settings = HarnessSettings.from_env(env)
    except SettingsError as error:
        print(error, file=sys.stderr)
        return 2
    k6 = K6Runner(SCRIPT, settings.target_url.rstrip("/"), settings.requests)
    results = run_benchmark(settings, k6, http_status, lambda: datetime.now(timezone.utc), time.sleep)
    return 0 if post_results(settings.results_url, settings.results_token, results, http_post, time.sleep) else 1


if __name__ == "__main__":
    sys.exit(main())
