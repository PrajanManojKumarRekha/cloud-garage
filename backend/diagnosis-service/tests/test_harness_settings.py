"""The harness reads everything from its environment and refuses to start on a bad setting."""

import json

import pytest

from app.harness.settings import HarnessSettings, SettingsError

REQUESTS = [{"method": "GET", "path": "/orders", "expectStatus": 200}]
ENV = {
    "TARGET_URL": "http://app:8000", "HEALTH_PATH": "/health", "REQUESTS_JSON": json.dumps(REQUESTS),
    "DURATION_SECONDS": "30", "VIRTUAL_USERS": "20", "SEEDS": "42,43,44", "VARIANT_ID": "sandboxA",
    "METRICS_JSON": '["latencyP95", "errorRate"]', "GATE_JSON": '[{"type": "maxErrorRate", "value": 0.01}]',
    "RESULTS_URL": "http://diagnosis:8080/internal/v1/sandbox-executions/x/results", "RESULTS_TOKEN": "secret-token",
}


def test_settings_are_read_from_the_environment_with_defaults():
    settings = HarnessSettings.from_env(ENV)

    assert (settings.target_url, settings.health_path, settings.requests) == ("http://app:8000", "/health", REQUESTS)
    assert (settings.duration_seconds, settings.virtual_users, settings.seeds) == (30, 20, [42, 43, 44])
    assert (settings.variant_id, settings.metrics) == ("sandboxA", ["latencyP95", "errorRate"])
    assert settings.gate == [{"type": "maxErrorRate", "value": 0.01}]
    assert (settings.tests_exit_code, settings.warmup_seconds, settings.health_timeout_seconds) == (None, 10, 120)


def test_a_test_exit_code_is_read_when_given():
    assert HarnessSettings.from_env({**ENV, "TESTS_EXIT_CODE": "3"}).tests_exit_code == 3


def test_every_missing_or_bad_setting_is_named_and_the_token_never_is():
    env = {**ENV, "SEEDS": "", "DURATION_SECONDS": "0", "REQUESTS_JSON": "{not json", "TARGET_URL": "ftp://x"}
    del env["VARIANT_ID"]

    with pytest.raises(SettingsError) as raised:
        HarnessSettings.from_env(env)

    message = str(raised.value)
    for name in ("SEEDS", "DURATION_SECONDS", "REQUESTS_JSON", "TARGET_URL", "VARIANT_ID"):
        assert name in message
    assert "secret-token" not in message


@pytest.mark.parametrize("seeds", ["1,2,3,4,5,6", "-1", "a,b"], ids=["more than 5 runs", "negative", "not numbers"])
def test_seeds_must_be_one_to_five_non_negative_numbers(seeds):
    with pytest.raises(SettingsError, match="SEEDS"):
        HarnessSettings.from_env({**ENV, "SEEDS": seeds})
