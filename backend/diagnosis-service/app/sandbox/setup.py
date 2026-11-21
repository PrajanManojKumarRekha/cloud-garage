"""Build the sandbox runner from the environment; real benchmarking is off unless DIAGNOSIS_SANDBOX_BACKEND asks.

DIAGNOSIS_SANDBOX_BACKEND           none (default), docker (a Docker engine next to this service) or remote (a sandbox
                                    worker machine, reached through Azure Storage)
DIAGNOSIS_SANDBOX_HARNESS_IMAGE     the harness image (default garage/sandbox-harness:dev, see harness/Dockerfile)
DIAGNOSIS_SANDBOX_RESULTS_URL       this service as the sandboxes reach it (default http://diagnosis-service:8080)
DIAGNOSIS_SANDBOX_RESULTS_NETWORK   the Docker network this service is on; unset when it runs outside Docker
DIAGNOSIS_SANDBOX_WORKDIR           where repositories are unpacked (default: the system's temporary folder)
DIAGNOSIS_SANDBOX_PIN_CPUS          auto (default: dedicated cores when the engine has 6 or more, or exactly 4) or off
For remote, exactly one of these (the worker has its own harness image, network and core pinning):
DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL         https://<account>.blob.core.windows.net, as this app's Azure identity
DIAGNOSIS_SANDBOX_STORAGE_CONNECTION_STRING   Azurite and local use only; real accounts have their keys switched off
For remote, DIAGNOSIS_SANDBOX_RESULTS_URL is this service's own address: the worker's reports are handed to it.
Repositories come from the Repository Integration Service (REPOSITORY_SERVICE_URI, INTERNAL_API_SECRET), like
the file reads.
"""

import os
from collections.abc import Mapping
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from app.sandbox.docker_backend import AUTO, DockerBackend
from app.sandbox.remote.backend import RemoteBackend
from app.sandbox.remote.transport import AzureStorageTransport
from app.sandbox.repository_source import RepositoryServiceArchiveSource
from app.sandbox.runner import SandboxBenchmarkRunner

DEFAULT_HARNESS_IMAGE = "garage/sandbox-harness:dev"
DEFAULT_RESULTS_URL = "http://diagnosis-service:8080"
DEFAULT_REPOSITORY_SERVICE_URI = "http://repository-integration-service:8080"


def _setting(env: Mapping[str, str], name: str) -> str | None:
    value = env.get(name, "").strip()
    return value or None


def _remote_backend(env: Mapping[str, str]) -> RemoteBackend:
    account_url = _setting(env, "DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL")
    connection = _setting(env, "DIAGNOSIS_SANDBOX_STORAGE_CONNECTION_STRING")
    if (account_url is None) == (connection is None):
        raise ValueError("the remote sandbox backend needs exactly one of DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL and "
                         "DIAGNOSIS_SANDBOX_STORAGE_CONNECTION_STRING")
    if account_url is not None:
        return RemoteBackend(AzureStorageTransport.from_account_url(account_url))
    return RemoteBackend(AzureStorageTransport.from_connection_string(connection))


def _docker_backend(env: Mapping[str, str]) -> DockerBackend:
    pin = (_setting(env, "DIAGNOSIS_SANDBOX_PIN_CPUS") or "auto").lower()
    if pin not in ("auto", "off"):
        raise ValueError("DIAGNOSIS_SANDBOX_PIN_CPUS must be auto or off")
    return DockerBackend(_setting(env, "DIAGNOSIS_SANDBOX_HARNESS_IMAGE") or DEFAULT_HARNESS_IMAGE,
                         _setting(env, "DIAGNOSIS_SANDBOX_RESULTS_NETWORK"), cpu_sets=AUTO if pin == "auto" else None)


def build_sandbox_runner(sessions: sessionmaker, env: Mapping[str, str] = os.environ) -> SandboxBenchmarkRunner | None:
    backend_name = (_setting(env, "DIAGNOSIS_SANDBOX_BACKEND") or "none").lower()
    if backend_name == "none":
        return None
    if backend_name not in ("docker", "remote"):
        raise ValueError("DIAGNOSIS_SANDBOX_BACKEND must be none, docker or remote")
    backend = _docker_backend(env) if backend_name == "docker" else _remote_backend(env)
    source = RepositoryServiceArchiveSource(_setting(env, "REPOSITORY_SERVICE_URI") or DEFAULT_REPOSITORY_SERVICE_URI,
                                            _setting(env, "INTERNAL_API_SECRET"))
    workdir = _setting(env, "DIAGNOSIS_SANDBOX_WORKDIR")
    return SandboxBenchmarkRunner(backend, source, sessions,
                                  _setting(env, "DIAGNOSIS_SANDBOX_RESULTS_URL") or DEFAULT_RESULTS_URL,
                                  workdir=Path(workdir) if workdir else None)
