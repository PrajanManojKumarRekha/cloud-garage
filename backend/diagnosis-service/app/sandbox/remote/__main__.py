"""The sandbox worker's entrypoint: `python -m app.sandbox.remote`.

Runs on the sandbox machine next to its Docker engine. It takes commands from Azure Storage, runs them on Docker, and
serves the results receiver that the harnesses (started on this machine) report to. Settings, all read once at start:

SANDBOX_STORAGE_ACCOUNT_URL         https://<account>.blob.core.windows.net, signed in as this machine's Azure identity
SANDBOX_STORAGE_CONNECTION_STRING   Azurite and local use only (set exactly one of the two)
SANDBOX_HARNESS_IMAGE               the harness image (default garage/sandbox-harness:dev)
SANDBOX_RESULTS_NETWORK             the Docker network the harnesses and this worker share (default
                                    garage-sandbox-results; created when missing), or none when the worker runs on
                                    the host's own network: the harnesses then use Docker's default bridge and reach
                                    the receiver at host.docker.internal
SANDBOX_RECEIVER_PORT               where the receiver listens (default 8090)
SANDBOX_RECEIVER_URL                the receiver as a harness reaches it (default http://sandbox-worker:<port>, so the
                                    worker runs as a container named sandbox-worker on the results network, or
                                    http://host.docker.internal:<port> when the results network is none)
SANDBOX_MAX_REPORT_BYTES            the largest report a harness may send (default 128 KiB)
SANDBOX_PIN_CPUS                    auto (default) or off, as DIAGNOSIS_SANDBOX_PIN_CPUS
"""

import asyncio
import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass

from app.sandbox.docker_backend import AUTO, DockerBackend
from app.sandbox.remote.receiver import MAX_BODY_BYTES, create_app
from app.sandbox.remote.transport import AzureStorageTransport
from app.sandbox.remote.worker import SandboxWorker



def _setting(env: Mapping[str, str], name: str) -> str | None:
    value = env.get(name, "").strip()
    return value or None


def _integer(env: Mapping[str, str], name: str, default: int, low: int, high: int) -> int:
    text = _setting(env, name)
    try:
        value = default if text is None else int(text)
    except ValueError:
        raise ValueError(f"{name} must be a whole number") from None
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


@dataclass(frozen=True)
class WorkerSettings:
    account_url: str | None
    connection_string: str | None
    harness_image: str
    results_network: str | None
    receiver_port: int
    receiver_url: str
    max_report_bytes: int
    pin_cpus: str

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "WorkerSettings":
        account_url = _setting(env, "SANDBOX_STORAGE_ACCOUNT_URL")
        connection_string = _setting(env, "SANDBOX_STORAGE_CONNECTION_STRING")
        if (account_url is None) == (connection_string is None):
            raise ValueError("set exactly one of SANDBOX_STORAGE_ACCOUNT_URL and SANDBOX_STORAGE_CONNECTION_STRING")
        port = _integer(env, "SANDBOX_RECEIVER_PORT", 8090, 1, 65535)
        network = _setting(env, "SANDBOX_RESULTS_NETWORK") or "garage-sandbox-results"
        network = None if network.lower() == "none" else network
        host = "sandbox-worker" if network else "host.docker.internal"
        pin = (_setting(env, "SANDBOX_PIN_CPUS") or "auto").lower()
        if pin not in ("auto", "off"):
            raise ValueError("SANDBOX_PIN_CPUS must be auto or off")
        return cls(
            account_url=account_url, connection_string=connection_string,
            harness_image=_setting(env, "SANDBOX_HARNESS_IMAGE") or "garage/sandbox-harness:dev",
            results_network=network,
            receiver_port=port,
            receiver_url=(_setting(env, "SANDBOX_RECEIVER_URL") or f"http://{host}:{port}").rstrip("/"),
            max_report_bytes=_integer(env, "SANDBOX_MAX_REPORT_BYTES", MAX_BODY_BYTES, 1024, 1024**3),
            pin_cpus=pin)


def _ensure_network(name: str) -> None:  # pragma: no cover - needs a Docker engine
    import docker
    from docker.errors import NotFound
    client = docker.from_env()
    try:
        client.networks.get(name)
    except NotFound:
        client.networks.create(name, driver="bridge")


async def serve(settings: WorkerSettings) -> None:  # pragma: no cover - covered by the remote end-to-end test
    import uvicorn
    if settings.account_url:
        transport = AzureStorageTransport.from_account_url(settings.account_url)
    else:
        transport = AzureStorageTransport.from_connection_string(settings.connection_string)
    if settings.results_network:
        await asyncio.to_thread(_ensure_network, settings.results_network)
    backend = DockerBackend(settings.harness_image, settings.results_network,
                            cpu_sets=AUTO if settings.pin_cpus == "auto" else None)
    worker = SandboxWorker(transport, backend, settings.receiver_url)
    receiver = uvicorn.Server(uvicorn.Config(create_app(transport, settings.max_report_bytes), host="0.0.0.0",
                                             port=settings.receiver_port, log_level="info"))
    tasks = {asyncio.create_task(worker.run_forever()), asyncio.create_task(receiver.serve())}
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for task in pending:
        task.cancel()
    for task in done:
        task.result()  # raises if the worker or the receiver died


def main() -> None:  # pragma: no cover
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    # The Azure SDK logs every request, headers included, at INFO, and the worker polls the queue every second.
    logging.getLogger("azure").setLevel(logging.WARNING)
    asyncio.run(serve(WorkerSettings.from_env()))


if __name__ == "__main__":  # pragma: no cover
    main()
