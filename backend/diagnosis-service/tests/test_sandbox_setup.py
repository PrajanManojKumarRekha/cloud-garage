"""Turning real benchmarking on and off with DIAGNOSIS_SANDBOX_* settings."""

from pathlib import Path

import pytest

from app.sandbox.docker_backend import DockerBackend
from app.sandbox.project_source import ProjectServiceArchiveSource
from app.sandbox.runner import SandboxBenchmarkRunner
from app.sandbox.setup import build_sandbox_runner

SESSIONS = object()


@pytest.mark.parametrize("env", [{}, {"DIAGNOSIS_SANDBOX_BACKEND": "none"}, {"DIAGNOSIS_SANDBOX_BACKEND": " "}],
                         ids=["unset", "none", "blank"])
def test_real_benchmarking_is_off_unless_asked_for(env):
    assert build_sandbox_runner(SESSIONS, env) is None


def test_the_docker_backend_uses_the_defaults():
    runner = build_sandbox_runner(SESSIONS, {"DIAGNOSIS_SANDBOX_BACKEND": "docker",
                                             "PROJECT_SERVICE_URI": "http://project-service:8080",
                                             "INTERNAL_API_SECRET": "configured"})

    assert isinstance(runner, SandboxBenchmarkRunner) and runner.sessions is SESSIONS
    assert isinstance(runner.backend, DockerBackend)
    assert (runner.backend.harness_image, runner.backend.results_network) == ("garage/sandbox-harness:dev", None)
    assert runner.results_base_url == "http://diagnosis-service:8080"
    assert isinstance(runner.source, ProjectServiceArchiveSource)
    assert runner.source.base_url == "http://project-service:8080"
    assert runner.workdir is None
    assert runner.backend.cpu_sets == "auto"


def test_every_setting_can_be_changed():
    runner = build_sandbox_runner(SESSIONS, {
        "DIAGNOSIS_SANDBOX_BACKEND": "Docker", "DIAGNOSIS_SANDBOX_HARNESS_IMAGE": "registry/harness:7",
        "DIAGNOSIS_SANDBOX_RESULTS_URL": "http://host.docker.internal:8000/",
        "DIAGNOSIS_SANDBOX_RESULTS_NETWORK": "garage-local", "DIAGNOSIS_SANDBOX_WORKDIR": "/tmp/sandboxes"})

    assert (runner.backend.harness_image, runner.backend.results_network) == ("registry/harness:7", "garage-local")
    assert runner.results_base_url == "http://host.docker.internal:8000"
    assert runner.workdir == Path("/tmp/sandboxes")


def test_core_pinning_can_be_turned_off():
    runner = build_sandbox_runner(SESSIONS, {"DIAGNOSIS_SANDBOX_BACKEND": "docker", "DIAGNOSIS_SANDBOX_PIN_CPUS": "off"})

    assert runner.backend.cpu_sets is None


def test_an_unknown_pinning_choice_is_refused_by_name():
    with pytest.raises(ValueError, match="DIAGNOSIS_SANDBOX_PIN_CPUS must be auto or off"):
        build_sandbox_runner(SESSIONS, {"DIAGNOSIS_SANDBOX_BACKEND": "docker", "DIAGNOSIS_SANDBOX_PIN_CPUS": "always"})


def test_an_unknown_backend_is_refused_by_name():
    with pytest.raises(ValueError, match="DIAGNOSIS_SANDBOX_BACKEND must be none or docker"):
        build_sandbox_runner(SESSIONS, {"DIAGNOSIS_SANDBOX_BACKEND": "azure"})
