"""Build the sandbox runner from the environment; real benchmarking is off unless DIAGNOSIS_SANDBOX_BACKEND asks.

DIAGNOSIS_SANDBOX_BACKEND           none (default) or docker
DIAGNOSIS_SANDBOX_HARNESS_IMAGE     the harness image (default garage/sandbox-harness:dev, see harness/Dockerfile)
DIAGNOSIS_SANDBOX_RESULTS_URL       this service as the sandboxes reach it (default http://diagnosis-service:8080)
DIAGNOSIS_SANDBOX_RESULTS_NETWORK   the Docker network this service is on; unset when it runs outside Docker
DIAGNOSIS_SANDBOX_WORKDIR           where repositories are unpacked (default: the system's temporary folder)
DIAGNOSIS_SANDBOX_PIN_CPUS          auto (default: dedicated cores when the engine has 6 or more) or off
Repositories come from Project Service (PROJECT_SERVICE_URI, INTERNAL_API_SECRET), like the file reads.
"""

import os
from collections.abc import Mapping
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from app.sandbox.docker_backend import AUTO, DockerBackend
from app.sandbox.project_source import ProjectServiceArchiveSource
from app.sandbox.runner import SandboxBenchmarkRunner

DEFAULT_HARNESS_IMAGE = "garage/sandbox-harness:dev"
DEFAULT_RESULTS_URL = "http://diagnosis-service:8080"
DEFAULT_PROJECT_SERVICE_URI = "http://project-service:8080"


def _setting(env: Mapping[str, str], name: str) -> str | None:
    value = env.get(name, "").strip()
    return value or None


def build_sandbox_runner(sessions: sessionmaker, env: Mapping[str, str] = os.environ) -> SandboxBenchmarkRunner | None:
    backend_name = (_setting(env, "DIAGNOSIS_SANDBOX_BACKEND") or "none").lower()
    if backend_name == "none":
        return None
    if backend_name != "docker":
        raise ValueError("DIAGNOSIS_SANDBOX_BACKEND must be none or docker")
    pin = (_setting(env, "DIAGNOSIS_SANDBOX_PIN_CPUS") or "auto").lower()
    if pin not in ("auto", "off"):
        raise ValueError("DIAGNOSIS_SANDBOX_PIN_CPUS must be auto or off")
    backend = DockerBackend(_setting(env, "DIAGNOSIS_SANDBOX_HARNESS_IMAGE") or DEFAULT_HARNESS_IMAGE,
                            _setting(env, "DIAGNOSIS_SANDBOX_RESULTS_NETWORK"),
                            cpu_sets=AUTO if pin == "auto" else None)
    source = ProjectServiceArchiveSource(_setting(env, "PROJECT_SERVICE_URI") or DEFAULT_PROJECT_SERVICE_URI,
                                         _setting(env, "INTERNAL_API_SECRET"))
    workdir = _setting(env, "DIAGNOSIS_SANDBOX_WORKDIR")
    return SandboxBenchmarkRunner(backend, source, sessions,
                                  _setting(env, "DIAGNOSIS_SANDBOX_RESULTS_URL") or DEFAULT_RESULTS_URL,
                                  workdir=Path(workdir) if workdir else None)
