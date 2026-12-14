"""Turning real benchmarking on and off with DIAGNOSIS_SANDBOX_* settings."""

from pathlib import Path

import pytest

from app.sandbox.docker_backend import DockerBackend
from app.sandbox import setup
from app.sandbox.remote.backend import RemoteBackend
from app.sandbox.remote.transport import MemoryTransport
from app.sandbox.repository_source import RepositoryServiceArchiveSource
from app.sandbox.runner import SandboxBenchmarkRunner
from app.sandbox.setup import build_sandbox_runner

SESSIONS = object()


@pytest.mark.parametrize("env", [{}, {"DIAGNOSIS_SANDBOX_BACKEND": "none"}, {"DIAGNOSIS_SANDBOX_BACKEND": " "}],
                         ids=["unset", "none", "blank"])
def test_real_benchmarking_is_off_unless_asked_for(env):
    assert build_sandbox_runner(SESSIONS, env) is None


def test_the_docker_backend_uses_the_defaults():
    runner = build_sandbox_runner(SESSIONS, {"DIAGNOSIS_SANDBOX_BACKEND": "docker",
                                             "INTERNAL_API_SECRET": "configured"})

    assert isinstance(runner, SandboxBenchmarkRunner) and runner.sessions is SESSIONS
    assert isinstance(runner.backend, DockerBackend)
    assert (runner.backend.harness_image, runner.backend.results_network) == ("garage/sandbox-harness:dev", None)
    assert runner.results_base_url == "http://diagnosis-service:8080"
    assert isinstance(runner.source, RepositoryServiceArchiveSource)
    assert runner.source.base_url == "http://repository-integration-service:8080"
    assert runner.workdir is None
    assert runner.backend.cpu_sets == "auto"


def test_every_setting_can_be_changed():
    runner = build_sandbox_runner(SESSIONS, {
        "DIAGNOSIS_SANDBOX_BACKEND": "Docker", "DIAGNOSIS_SANDBOX_HARNESS_IMAGE": "registry/harness:7",
        "DIAGNOSIS_SANDBOX_RESULTS_URL": "http://host.docker.internal:8000/",
        "DIAGNOSIS_SANDBOX_RESULTS_NETWORK": "garage-local", "DIAGNOSIS_SANDBOX_WORKDIR": "/tmp/sandboxes",
        "REPOSITORY_SERVICE_URI": "http://repositories.internal:9000"})

    assert (runner.backend.harness_image, runner.backend.results_network) == ("registry/harness:7", "garage-local")
    assert runner.results_base_url == "http://host.docker.internal:8000"
    assert runner.workdir == Path("/tmp/sandboxes")
    assert runner.source.base_url == "http://repositories.internal:9000"


def test_core_pinning_can_be_turned_off():
    runner = build_sandbox_runner(SESSIONS, {"DIAGNOSIS_SANDBOX_BACKEND": "docker", "DIAGNOSIS_SANDBOX_PIN_CPUS": "off"})

    assert runner.backend.cpu_sets is None


def test_an_unknown_pinning_choice_is_refused_by_name():
    with pytest.raises(ValueError, match="DIAGNOSIS_SANDBOX_PIN_CPUS must be auto or off"):
        build_sandbox_runner(SESSIONS, {"DIAGNOSIS_SANDBOX_BACKEND": "docker", "DIAGNOSIS_SANDBOX_PIN_CPUS": "always"})


def test_an_unknown_backend_is_refused_by_name_and_remote_is_listed():
    with pytest.raises(ValueError, match="DIAGNOSIS_SANDBOX_BACKEND must be none, docker or remote"):
        build_sandbox_runner(SESSIONS, {"DIAGNOSIS_SANDBOX_BACKEND": "azure"})


class FakeTransportFactory:
    """Stands in for AzureStorageTransport, recording how it was asked to connect."""

    def __init__(self):
        self.calls = []
        self.transport = MemoryTransport()

    def from_account_url(self, url, **options):
        self.calls.append(("account_url", url))
        return self.transport

    def from_connection_string(self, text, **options):
        self.calls.append(("connection_string", text))
        return self.transport


@pytest.fixture
def factory(monkeypatch):
    fake = FakeTransportFactory()
    monkeypatch.setattr(setup, "AzureStorageTransport", fake)
    return fake


REMOTE = {"DIAGNOSIS_SANDBOX_BACKEND": "remote", "REPOSITORY_SERVICE_URI": "http://repository-integration-service:8080"}


def test_the_remote_backend_connects_with_the_machines_azure_identity(factory):
    runner = build_sandbox_runner(SESSIONS, {**REMOTE, "DIAGNOSIS_SANDBOX_RESULTS_URL": "https://diagnosis.example/",
                                             "DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL":
                                                 "https://garagesandbox.blob.core.windows.net"})

    assert factory.calls == [("account_url", "https://garagesandbox.blob.core.windows.net")]
    assert isinstance(runner, SandboxBenchmarkRunner) and isinstance(runner.backend, RemoteBackend)
    assert runner.backend.transport is factory.transport
    assert runner.results_base_url == "https://diagnosis.example"
    assert isinstance(runner.source, RepositoryServiceArchiveSource)


def test_the_remote_backend_can_be_built_from_a_connection_string_for_local_use(factory):
    runner = build_sandbox_runner(
        SESSIONS, {**REMOTE, "DIAGNOSIS_SANDBOX_STORAGE_CONNECTION_STRING": "UseDevelopmentStorage=true"})

    assert factory.calls == [("connection_string", "UseDevelopmentStorage=true")]
    assert isinstance(runner.backend, RemoteBackend)


@pytest.mark.parametrize("storage", [
    {}, {"DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL": " ", "DIAGNOSIS_SANDBOX_STORAGE_CONNECTION_STRING": ""},
    {"DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL": "https://a.blob.core.windows.net",
     "DIAGNOSIS_SANDBOX_STORAGE_CONNECTION_STRING": "UseDevelopmentStorage=true"}], ids=["neither", "blank", "both"])
def test_the_remote_backend_needs_exactly_one_storage_setting(factory, storage):
    with pytest.raises(ValueError, match="exactly one of DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL and "
                                         "DIAGNOSIS_SANDBOX_STORAGE_CONNECTION_STRING"):
        build_sandbox_runner(SESSIONS, {**REMOTE, **storage})

    assert factory.calls == []  # nothing was connected before the settings were checked
