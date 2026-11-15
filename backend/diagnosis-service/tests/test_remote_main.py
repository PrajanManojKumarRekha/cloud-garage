"""The worker's settings (SANDBOX_*), read once at start-up and refused by name when wrong."""

import logging

import pytest

from app.sandbox.remote.__main__ import WorkerSettings

ACCOUNT = {"SANDBOX_STORAGE_ACCOUNT_URL": "https://garagesandbox.blob.core.windows.net"}


def test_defaults_for_an_azure_account():
    settings = WorkerSettings.from_env(ACCOUNT)

    assert settings.account_url == "https://garagesandbox.blob.core.windows.net"
    assert settings.connection_string is None
    assert settings.harness_image == "garage/sandbox-harness:dev"
    assert settings.results_network == "garage-sandbox-results"
    assert settings.receiver_port == 8090
    assert settings.receiver_url == "http://sandbox-worker:8090"
    assert settings.max_report_bytes == 128 * 1024
    assert settings.pin_cpus == "auto"


def test_every_setting_can_be_changed():
    settings = WorkerSettings.from_env({
        "SANDBOX_STORAGE_CONNECTION_STRING": "UseDevelopmentStorage=true", "SANDBOX_HARNESS_IMAGE": "acr/harness:7",
        "SANDBOX_RESULTS_NETWORK": "results", "SANDBOX_RECEIVER_PORT": "9000",
        "SANDBOX_RECEIVER_URL": "http://worker.internal:9000/", "SANDBOX_MAX_REPORT_BYTES": "2000000",
        "SANDBOX_PIN_CPUS": "OFF"})

    assert (settings.account_url, settings.connection_string) == (None, "UseDevelopmentStorage=true")
    assert (settings.harness_image, settings.results_network) == ("acr/harness:7", "results")
    assert (settings.receiver_port, settings.receiver_url) == (9000, "http://worker.internal:9000")
    assert (settings.max_report_bytes, settings.pin_cpus) == (2_000_000, "off")


@pytest.mark.parametrize("storage", [
    {}, {"SANDBOX_STORAGE_ACCOUNT_URL": " "},
    {**ACCOUNT, "SANDBOX_STORAGE_CONNECTION_STRING": "UseDevelopmentStorage=true"}], ids=["neither", "blank", "both"])
def test_exactly_one_storage_setting_is_needed(storage):
    with pytest.raises(ValueError, match="exactly one of SANDBOX_STORAGE_ACCOUNT_URL and "
                                         "SANDBOX_STORAGE_CONNECTION_STRING"):
        WorkerSettings.from_env(storage)


@pytest.mark.parametrize("name,value", [
    ("SANDBOX_RECEIVER_PORT", "eighty"), ("SANDBOX_RECEIVER_PORT", "0"), ("SANDBOX_RECEIVER_PORT", "70000"),
    ("SANDBOX_MAX_REPORT_BYTES", "-1"), ("SANDBOX_MAX_REPORT_BYTES", "big"), ("SANDBOX_PIN_CPUS", "always")])
def test_a_bad_value_is_refused_by_name(name, value):
    with pytest.raises(ValueError, match=name):
        WorkerSettings.from_env({**ACCOUNT, name: value})


def test_starting_the_worker_quiets_the_azure_sdk_request_log(monkeypatch):
    # The SDK logs every request at INFO, and the worker polls the queue about once a second.
    from app.sandbox.remote import __main__ as entrypoint

    async def no_serve(settings):
        return None

    azure = logging.getLogger("azure")
    monkeypatch.setattr(azure, "level", logging.NOTSET)
    monkeypatch.setenv("SANDBOX_STORAGE_CONNECTION_STRING", "UseDevelopmentStorage=true")
    monkeypatch.setattr(entrypoint, "serve", no_serve)

    entrypoint.main()

    assert azure.level == logging.WARNING


def test_the_results_network_can_be_turned_off_for_a_worker_on_the_host_network():
    # On the sandbox machine the worker runs on the host's own network, so the harnesses (on Docker's default
    # bridge) reach its receiver at the host gateway instead of by a container name on a shared network.
    settings = WorkerSettings.from_env({**ACCOUNT, "SANDBOX_RESULTS_NETWORK": " None "})

    assert settings.results_network is None
    assert settings.receiver_url == "http://host.docker.internal:8090"


def test_an_explicit_receiver_url_wins_when_the_results_network_is_off():
    settings = WorkerSettings.from_env({**ACCOUNT, "SANDBOX_RESULTS_NETWORK": "none",
                                        "SANDBOX_RECEIVER_PORT": "9000", "SANDBOX_RECEIVER_URL": "http://gw:9000/"})

    assert (settings.results_network, settings.receiver_url) == (None, "http://gw:9000")
