"""The harness's settings, read from its environment. A bad setting stops it before anything runs."""

import json
from collections.abc import Mapping
from dataclasses import dataclass

MAX_RUNS = 5


class SettingsError(Exception):
    """One or more settings are missing or wrong; the message names each one (never a value)."""


@dataclass(frozen=True)
class HarnessSettings:
    target_url: str
    health_path: str
    requests: list[dict]
    duration_seconds: int
    virtual_users: int
    seeds: list[int]
    variant_id: str
    metrics: list[str]
    gate: list[dict]
    results_url: str
    results_token: str
    tests_exit_code: int | None = None
    warmup_seconds: int = 10
    health_timeout_seconds: int = 120

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "HarnessSettings":
        reader = _Reader(env)
        settings = cls(
            target_url=reader.url("TARGET_URL"),
            health_path=reader.path("HEALTH_PATH"),
            requests=reader.json_list("REQUESTS_JSON", dict),
            duration_seconds=reader.integer("DURATION_SECONDS", 1, 3600),
            virtual_users=reader.integer("VIRTUAL_USERS", 1, 1000),
            seeds=reader.seeds("SEEDS"),
            variant_id=reader.text("VARIANT_ID"),
            metrics=reader.json_list("METRICS_JSON", str),
            gate=reader.json_list("GATE_JSON", dict, allow_empty=True),
            results_url=reader.url("RESULTS_URL"),
            results_token=reader.text("RESULTS_TOKEN"),
            tests_exit_code=reader.integer("TESTS_EXIT_CODE", -255, 255, default=None),
            warmup_seconds=reader.integer("WARMUP_SECONDS", 0, 300, default=10),
            health_timeout_seconds=reader.integer("HEALTH_TIMEOUT_SECONDS", 1, 600, default=120),
        )
        if reader.problems:
            raise SettingsError("Bad harness settings: " + "; ".join(reader.problems))
        return settings


class _Reader:
    """Collects every problem instead of stopping at the first; messages name the setting, not its value."""

    def __init__(self, env: Mapping[str, str]) -> None:
        self.env = env
        self.problems: list[str] = []

    def _raw(self, name: str) -> str | None:
        value = self.env.get(name, "").strip()
        if not value:
            self.problems.append(f"{name} is missing")
            return None
        return value

    def text(self, name: str) -> str:
        return self._raw(name) or ""

    def url(self, name: str) -> str:
        value = self._raw(name)
        if value is not None and not value.startswith(("http://", "https://")):
            self.problems.append(f"{name} must be an http or https URL")
        return value or ""

    def path(self, name: str) -> str:
        value = self._raw(name)
        if value is not None and not value.startswith("/"):
            self.problems.append(f"{name} must start with /")
        return value or ""

    def integer(self, name: str, low: int, high: int, default: int | None | type = ...) -> int | None:
        raw = self.env.get(name, "").strip()
        if not raw and default is not ...:
            return default
        if not raw:
            self.problems.append(f"{name} is missing")
            return 0
        try:
            value = int(raw)
        except ValueError:
            value = None
        if value is None or not low <= value <= high:
            self.problems.append(f"{name} must be a whole number from {low} to {high}")
            return 0
        return value

    def seeds(self, name: str) -> list[int]:
        raw = self._raw(name)
        if raw is None:
            return []
        try:
            seeds = [int(part) for part in raw.split(",")]
        except ValueError:
            seeds = []
        if not 1 <= len(seeds) <= MAX_RUNS or any(seed < 0 for seed in seeds):
            self.problems.append(f"{name} must be 1 to {MAX_RUNS} comma-separated whole numbers, 0 or more")
            return []
        return seeds

    def json_list(self, name: str, item_type: type, allow_empty: bool = False) -> list:
        raw = self._raw(name)
        if raw is None:
            return []
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            value = None
        if (not isinstance(value, list) or not all(isinstance(item, item_type) for item in value)
                or (not value and not allow_empty)):
            self.problems.append(f"{name} must be a JSON list of {item_type.__name__} values")
            return []
        return value
