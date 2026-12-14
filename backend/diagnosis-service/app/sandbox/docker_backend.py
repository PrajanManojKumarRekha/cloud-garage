"""The sandbox backend on a Docker engine (local development and the demo).

Each sandbox gets its own internal Docker network: the user's service, its dependencies and its seed and test
commands can reach each other by name but not the internet, the host or the other Compose services. Order:
dependencies (pulled when missing, each waited for on its port), the seed command, the test command (its exit
code becomes the harness's TESTS_EXIT_CODE), the service (alias `app`), then the harness, which alone is also
attached to the network the diagnosis service listens on (`results_network`), or to the default bridge with a
route to the host when the service runs outside Docker. Everything carries the label garage.sandbox=<ref>, so
stop() removes exactly what start() made; a start that fails removes what it made before raising.

The user's code (seed, tests, service) runs with every Linux capability dropped, no privilege escalation, and
CPU, memory and process limits. The results credential is passed only in the harness's environment.

Measured containers (the service, its dependencies and the harness) get dedicated CPU cores (`cpu_sets`) rather
than a CPU quota when the engine has a layout for its cores (6 or more, or exactly 4): a quota pauses a container
whenever it uses up its share of a 100 ms period, which adds tens of milliseconds to the slowest requests and made
identical code measure 30% apart. With pinned cores identical code measured within 7% (see the README). Cores 0-1
are left to the engine, or core 0 alone on a 4-core engine (the sandbox VM), where the dependencies get core 1, the
service core 2 and the harness core 3.

Docker access is root-equivalent on the host: give this service the Docker socket only on a development machine.
"""

import asyncio
import json
import logging
from dataclasses import dataclass
from pathlib import Path

import docker
import requests
from docker.errors import APIError, BuildError, DockerException, ImageNotFound, NotFound

from app.sandbox.errors import BackendUnavailable, BuildFailed, StartFailed
from app.sandbox.ownership import build_ownership_labels
from app.sandbox.runner import ExecutionSpec
from app.spec.locking import utc_now

logger = logging.getLogger(__name__)

LABEL = "garage.sandbox"
APP_ALIAS = "app"
APP_LIMITS = {"mem_limit": "2g", "nano_cpus": 1_000_000_000, "pids_limit": 512}
DEPENDENCY_LIMITS = {"mem_limit": "1g", "nano_cpus": 1_000_000_000, "pids_limit": 512}
HARNESS_LIMITS = {"mem_limit": "512m", "nano_cpus": 500_000_000, "pids_limit": 256}
USER_CODE = {"cap_drop": ["ALL"], "security_opt": ["no-new-privileges"]}
TRUSTED = {"security_opt": ["no-new-privileges"]}
COMMAND_TIMEOUT_SECONDS = 600
PORT_WAIT_SECONDS = 60
MAX_REASON_CHARS = 300
# Run with the harness image's Python: exit 0 once host:port accepts a connection, 1 after the given seconds.
PORT_CHECK = (
    "import socket,sys,time\n"
    "host, port, end = sys.argv[1], int(sys.argv[2]), time.time() + float(sys.argv[3])\n"
    "while time.time() < end:\n"
    "    try:\n"
    "        socket.create_connection((host, port), 2).close(); sys.exit(0)\n"
    "    except OSError:\n"
    "        time.sleep(1)\n"
    "sys.exit(1)\n"
)
_UNREACHABLE = (requests.exceptions.RequestException, DockerException)


@dataclass(frozen=True)
class CpuSets:
    """Dedicated cores (Docker cpuset syntax, e.g. "3-4") for each measured role."""

    app: str
    harness: str
    dependencies: str


AUTO = "auto"  # pin when the engine has a layout for its core count, else use quotas
PINNED = CpuSets(app="2", harness="3-4", dependencies="5")
MIN_CPUS_TO_PIN = 6
# The sandbox VM has exactly 4 cores: core 0 stays with the engine and the sandbox worker, one core each for the rest.
PINNED_FOUR_CORES = CpuSets(app="2", harness="3", dependencies="1")
FOUR_CORES = 4


def _limits(base: dict, cpuset: str | None) -> dict:
    """`base` with its CPU quota replaced by dedicated cores, when there are any."""
    if not cpuset:
        return base
    return {**{key: value for key, value in base.items() if key != "nano_cpus"}, "cpuset_cpus": cpuset}


def _clip(text: str) -> str:
    return " ".join(str(text).split())[:MAX_REASON_CHARS]


def _is_client_error(error: APIError) -> bool:
    response = getattr(error, "response", None)
    status = getattr(response, "status_code", None)
    return status is not None and 400 <= status < 500


class DockerBackend:
    """SandboxBackend on a Docker engine. The engine is found from the environment (DOCKER_HOST or the socket)."""

    def __init__(self, harness_image: str, results_network: str | None = None, *, client=None,
                 cpu_sets: CpuSets | str | None = None) -> None:
        self.harness_image = harness_image
        self.results_network = results_network
        self._client = client
        self.cpu_sets = cpu_sets

    def _pinned(self, client) -> CpuSets | None:
        if self.cpu_sets == AUTO:
            cores = int(client.info().get("NCPU", 0))
            if cores >= MIN_CPUS_TO_PIN:
                self.cpu_sets = PINNED
            elif cores == FOUR_CORES:
                self.cpu_sets = PINNED_FOUR_CORES
            else:
                self.cpu_sets = None
                logger.warning("The Docker engine has %d cores and there is no core layout for that many; sandboxes "
                               "use CPU quotas, which measure less evenly", cores)
        return self.cpu_sets

    def _docker(self):
        if self._client is None:
            try:
                self._client = docker.from_env()
            except _UNREACHABLE as error:
                raise BackendUnavailable("the Docker engine could not be reached") from error
        return self._client

    # build ---------------------------------------------------------------------------------------

    async def build(self, context_dir: Path, dockerfile: str, image: str) -> None:
        await asyncio.to_thread(self._build, context_dir, dockerfile, image)

    def _build(self, context_dir: Path, dockerfile: str, image: str) -> None:
        try:
            self._docker().images.build(path=str(context_dir), dockerfile=dockerfile, tag=image, rm=True,
                                        forcerm=True, labels={LABEL: "image"})
        except BuildError as error:
            raise BuildFailed(_clip(error.msg)) from None
        except APIError as error:
            if _is_client_error(error):
                raise BuildFailed(_clip(error.explanation or str(error))) from None
            raise BackendUnavailable("the Docker engine failed while building") from error
        except _UNREACHABLE as error:
            raise BackendUnavailable("the Docker engine could not be reached") from error

    # start ---------------------------------------------------------------------------------------

    async def start(self, spec: ExecutionSpec, diagnosis_id: str, worker_id: str = "unknown-worker") -> str:
        return await asyncio.to_thread(self._start, spec, diagnosis_id, worker_id)

    def _start(self, spec: ExecutionSpec, diagnosis_id: str, worker_id: str = "unknown-worker") -> str:
        ref = f"garage-{spec.execution_id.hex[:12]}"
        ownership_labels = build_ownership_labels(
            spec.execution_id, diagnosis_id, worker_id, utc_now()
        )
        client = self._docker()
        try:
            network_labels = {LABEL: ref}
            network_labels.update(ownership_labels)
            client.networks.create(ref, driver="bridge", internal=True, labels=network_labels)
            self._start_inside(client, ref, spec, ownership_labels)
            return ref
        except StartFailed:
            self._stop(ref)
            raise
        except APIError as error:
            self._stop_quietly(ref)
            if _is_client_error(error):
                raise StartFailed(f"the sandbox could not be started: {_clip(error.explanation or str(error))}") \
                    from None
            raise BackendUnavailable("the Docker engine failed while starting a sandbox") from error
        except _UNREACHABLE as error:
            self._stop_quietly(ref)
            raise BackendUnavailable("the Docker engine could not be reached") from error

    def _start_inside(self, client, ref: str, spec: ExecutionSpec, ownership_labels: dict[str, str] | None = None) -> None:
        target = spec.target
        env = dict(target.get("env", {}))
        pinned = self._pinned(client)
        for dependency in target.get("dependencies", []):
            self._ensure_image(client, dependency["image"])
            self._container(client, ref, dependency["image"], f"{ref}-{dependency['name']}", dependency["name"],
                            ownership_labels=ownership_labels,
                            environment=dict(dependency.get("env", {})),
                            **_limits(DEPENDENCY_LIMITS, pinned and pinned.dependencies), **TRUSTED).start()
        for dependency in target.get("dependencies", []):
            if "port" in dependency and not self._port_opens(client, ref, dependency):
                raise StartFailed(f"the dependency {dependency['name']} did not open port {dependency['port']} "
                                  f"within {PORT_WAIT_SECONDS} s")
        if target.get("seedCommand"):
            code = self._run_once(client, ref, spec.image, f"{ref}-seed", target["seedCommand"], env)
            if code != 0:
                raise StartFailed(f"the seed command exited with {code}")
        tests_exit = None
        if target.get("testCommand"):
            tests_exit = self._run_once(client, ref, spec.image, f"{ref}-tests", target["testCommand"], env)
        self._container(client, ref, spec.image, f"{ref}-app", APP_ALIAS, ownership_labels=ownership_labels, environment=env,
                        **_limits(APP_LIMITS, pinned and pinned.app), **USER_CODE).start()
        extra = {} if self.results_network else {"extra_hosts": {"host.docker.internal": "host-gateway"}}
        harness = self._container(client, ref, self.harness_image, f"{ref}-harness", "harness",
                                  ownership_labels=ownership_labels,
                                  environment=self._harness_env(spec, tests_exit),
                                  **_limits(HARNESS_LIMITS, pinned and pinned.harness), **TRUSTED, **extra)
        client.networks.get(self.results_network or "bridge").connect(harness)
        harness.start()
        logger.info("Sandbox %s started for %s", ref, spec.variant_id)

    @staticmethod
    def _container(client, ref: str, image: str, name: str, alias: str, ownership_labels: dict[str, str] | None = None, **options):
        base_labels = {LABEL: ref}
        if ownership_labels:
            base_labels.update(ownership_labels)
        return client.containers.create(
            image, name=name, network=ref, labels=base_labels,
            networking_config={ref: client.api.create_endpoint_config(aliases=[alias])}, **options)

    @staticmethod
    def _ensure_image(client, image: str) -> None:
        try:
            client.images.get(image)
        except ImageNotFound:
            try:
                client.images.pull(image)
            except (NotFound, APIError) as error:
                raise StartFailed(f"the image {image} could not be pulled") from error

    def _run_once(self, client, ref: str, image: str, name: str, command: list[str], env: dict, **options) -> int:
        """Run a one-off container to the end and return its exit code; it is always removed."""
        container = self._container(client, ref, image, name, name.rsplit("-", 1)[-1], command=command,
                                    environment=env, **APP_LIMITS, **(options or USER_CODE))
        try:
            container.start()
            try:
                return int(container.wait(timeout=COMMAND_TIMEOUT_SECONDS)["StatusCode"])
            except requests.exceptions.ReadTimeout:
                raise StartFailed(f"{name.rsplit('-', 1)[-1]} command did not finish within "
                                  f"{COMMAND_TIMEOUT_SECONDS} s") from None
        finally:
            container.remove(force=True)

    def _port_opens(self, client, ref: str, dependency: dict) -> bool:
        name = f"{ref}-{dependency['name']}-wait"
        container = self._container(client, ref, self.harness_image, name, name.rsplit("-", 1)[-1],
                                    entrypoint=["python3", "-c", PORT_CHECK],
                                    command=[dependency["name"], str(dependency["port"]), str(PORT_WAIT_SECONDS)],
                                    **HARNESS_LIMITS, **TRUSTED)
        try:
            container.start()
            return int(container.wait(timeout=PORT_WAIT_SECONDS + 30)["StatusCode"]) == 0
        finally:
            container.remove(force=True)

    @staticmethod
    def _harness_env(spec: ExecutionSpec, tests_exit: int | None) -> dict[str, str]:
        target = spec.target
        env = {
            "TARGET_URL": f"http://{APP_ALIAS}:{target['port']}",
            "HEALTH_PATH": target["healthPath"],
            "REQUESTS_JSON": json.dumps(target["requests"]),
            "DURATION_SECONDS": str(spec.duration_seconds),
            "VIRTUAL_USERS": str(spec.virtual_users),
            "WARMUP_SECONDS": "10",
            "SEEDS": ",".join(str(seed) for seed in spec.seeds),
            "VARIANT_ID": spec.variant_id,
            "METRICS_JSON": json.dumps(spec.metrics),
            "GATE_JSON": json.dumps(spec.gate),
            "RESULTS_URL": spec.results_url,
            "RESULTS_TOKEN": spec.token,
        }
        if tests_exit is not None:
            env["TESTS_EXIT_CODE"] = str(tests_exit)
        return env

    # finished, stop, remove_image ----------------------------------------------------------------

    async def finished(self, ref: str) -> bool:
        return await asyncio.to_thread(self._finished, ref)

    def _finished(self, ref: str) -> bool:
        try:
            harness = self._docker().containers.get(f"{ref}-harness")
            harness.reload()
        except NotFound:
            return True
        except _UNREACHABLE as error:
            raise BackendUnavailable("the Docker engine could not be reached") from error
        return harness.status in ("exited", "dead")

    async def stop(self, ref: str) -> None:
        await asyncio.to_thread(self._stop, ref)

    def _stop(self, ref: str) -> None:
        client = self._docker()
        for container in client.containers.list(all=True, filters={"label": f"{LABEL}={ref}"}):
            try:
                container.remove(force=True)
            except NotFound:
                pass
        for network in client.networks.list(names=[ref]):
            if network.attrs.get("Labels", {}).get(LABEL) == ref:
                try:
                    network.remove()
                except NotFound:
                    pass

    async def stop_all(self) -> None:
        """Remove every sandbox's containers and network, for example ones left by a worker that crashed."""
        await asyncio.to_thread(self._stop_all)

    def _stop_all(self) -> None:
        client = self._docker()
        containers = client.containers.list(all=True, filters={"label": LABEL})
        networks = client.networks.list(filters={"label": LABEL})
        refs = {container.labels.get(LABEL) for container in containers}
        refs |= {network.attrs.get("Labels", {}).get(LABEL) for network in networks}
        for ref in sorted(ref for ref in refs if ref):
            self._stop(ref)

    def _stop_quietly(self, ref: str) -> None:
        try:
            self._stop(ref)
        except Exception:  # the engine is already failing; the next stop() or a sweep cleans up
            logger.warning("Sandbox %s could not be cleaned up", ref)

    async def remove_image(self, image: str) -> None:
        await asyncio.to_thread(self._remove_image, image)

    def _remove_image(self, image: str) -> None:
        try:
            self._docker().images.remove(image, force=True)
        except ImageNotFound:
            pass
