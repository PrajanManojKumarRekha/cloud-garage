"""Running k6 once: write the run's request schedule, start k6 without a shell, read its summary."""

import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

SUMMARY_STATS = "avg,min,max,p(50),p(95),p(99)"
TIMEOUT_MARGIN_SECONDS = 120
MAX_OUTPUT_CHARS = 500


@dataclass(frozen=True)
class K6Run:
    duration_seconds: int
    virtual_users: int
    schedule: list[int]


@dataclass(frozen=True)
class K6Outcome:
    """k6's exit code, its summary (None when it wrote none) and the end of its output, for error messages."""

    exit_code: int
    summary: dict | None
    output_tail: str


class K6Runner:
    """Runs the bundled k6 script against `target_url`; callable as `runner(K6Run) -> K6Outcome`."""

    def __init__(self, script: Path, target_url: str, requests: list[dict], binary: str = "k6") -> None:
        self.script = script
        self.target_url = target_url
        self.requests = requests
        self.binary = binary

    def __call__(self, run: K6Run) -> K6Outcome:
        with tempfile.TemporaryDirectory(prefix="k6-run-") as folder:
            work = Path(folder)
            (work / "schedule.json").write_text(json.dumps(run.schedule), encoding="utf-8")
            (work / "requests.json").write_text(json.dumps(self.requests), encoding="utf-8")
            summary_path = work / "summary.json"
            command = [
                self.binary, "run", "--quiet", "--no-color",
                "--vus", str(run.virtual_users), "--duration", f"{run.duration_seconds}s",
                "--summary-trend-stats", SUMMARY_STATS, "--summary-export", str(summary_path),
                "-e", f"TARGET_URL={self.target_url}",
                "-e", f"SCHEDULE_FILE={work / 'schedule.json'}",
                "-e", f"REQUESTS_FILE={work / 'requests.json'}",
                str(self.script),
            ]
            try:
                done = subprocess.run(command, capture_output=True, text=True,
                                      timeout=run.duration_seconds + TIMEOUT_MARGIN_SECONDS, check=False)
            except subprocess.TimeoutExpired:
                return K6Outcome(-1, None, "k6 did not finish in time")
            except OSError as error:
                return K6Outcome(-1, None, f"k6 could not start: {error.strerror}")
            summary = None
            if summary_path.is_file():
                try:
                    summary = json.loads(summary_path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    summary = None
            output = (done.stderr or done.stdout or "").strip()
            return K6Outcome(done.returncode, summary, output[-MAX_OUTPUT_CHARS:])
