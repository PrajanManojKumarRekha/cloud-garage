"""The Docker sandbox backend, against a fake Docker client that records every call.

A real Docker run of the whole flow is the docker-marked end-to-end test (see the README)."""

from pathlib import Path
from uuid import UUID

import pytest
import requests
from docker.errors import APIError, BuildError, ImageNotFound, NotFound

from app.sandbox.docker_backend import AUTO, LABEL, CpuSets, DockerBackend
from app.sandbox.errors import BackendUnavailable, BuildFailed, StartFailed
from app.sandbox.runner import ExecutionSpec

EXECUTION = UUID("12345678-1234-4234-8234-1234567890ab")
DIAGNOSIS = UUID("33333333-3333-4333-8333-333333333333")
REF = "garage-123456781234"
TARGET = {"repositoryId": "33333333-3333-4333-8333-333333333333", "port": 8000, "healthPath": "/health",
          "env": {"DATABASE_URL": "postgresql://app:app@db:5432/orders"},
          "seedCommand": ["python", "-m", "app.seed"], "testCommand": ["pytest", "-q"],
          "dependencies": [{"name": "db", "image": "postgres:16", "port": 5432, "env": {"POSTGRES_PASSWORD": "app"}}],
          "requests": [{"method": "GET", "path": "/orders", "expectStatus": 200}]}
SECRET = "results-credential-for-this-run"


def spec(target=TARGET) -> ExecutionSpec:
    return ExecutionSpec(execution_id=EXECUTION, variant_id="sandboxA", image="garage-sandbox/abc-sandboxa:1",
                         target=target, seeds=[7, 8, 9], duration_seconds=60, virtual_users=10,
                         metrics=["latencyP95"], gate=[{"type": "testsPass"}],
                         results_url="http://diagnosis-service:8080/internal/v1/sandbox-executions/x/results",
                         timeout_seconds=525, token=SECRET)


class Container:
    def __init__(self, client, image, kwargs):
        self.client, self.image, self.kwargs = client, image, kwargs
        self.name = kwargs["name"]
        self.labels = kwargs.get("labels", {})
        self.status, self.removed = "created", False

    def start(self):
        self.client.events.append(("start", self.name))
        self.status = "running"

    def wait(self, timeout=None):
        self.status = "exited"
        role = self.name.rsplit("-", 1)[-1]
        return {"StatusCode": self.client.exit_codes.get(role, 0)}

    def reload(self):
        pass

    def remove(self, force=False):
        self.removed = True
        self.client.events.append(("remove", self.name))


class Network:
    def __init__(self, client, name, kwargs):
        self.client, self.name, self.kwargs, self.attrs = client, name, kwargs, {"Labels": kwargs.get("labels", {})}
        self.connected, self.removed = [], False

    def connect(self, container, **kwargs):
        self.connected.append(container.name)
        self.client.events.append(("connect", self.name, container.name))

    def remove(self):
        self.removed = True


class Client:
    def __init__(self, exit_codes=None, missing_images=(), build_error=None, down=False, unpullable=(), cpus=10):
        self.exit_codes, self.missing, self.build_error, self.cpus = exit_codes or {}, set(missing_images), build_error, cpus
        self.down, self.unpullable = down, set(unpullable)
        self.events, self.containers_made, self.networks_made, self.built, self.pulled, self.removed_images = (
            [], {}, {}, [], [], [])
        self.containers, self.networks, self.images, self.api = self, _Networks(self), _Images(self), _Api()

    def info(self):
        return {"NCPU": self.cpus}

    # containers
    def create(self, image, **kwargs):
        if self.down:
            raise requests.exceptions.ConnectionError("refused")
        container = Container(self, image, kwargs)
        self.containers_made[container.name] = container
        return container

    def get(self, name):
        if name not in self.containers_made or self.containers_made[name].removed:
            raise NotFound("no such container")
        return self.containers_made[name]

    def list(self, all=False, filters=None):
        label = (filters or {}).get("label", "")
        key, has_value, value = label.partition("=")
        return [c for c in self.containers_made.values()
                if not c.removed and key in c.labels and (not has_value or c.labels[key] == value)]


class _Networks:
    def __init__(self, client):
        self.client = client

    def create(self, name, **kwargs):
        network = Network(self.client, name, kwargs)
        self.client.networks_made[name] = network
        return network

    def get(self, name):
        return self.client.networks_made.setdefault(name, Network(self.client, name, {}))

    def list(self, names=None, filters=None):
        label = (filters or {}).get("label")
        return [n for n in self.client.networks_made.values() if not n.removed
                and (names is None or n.name in names) and (label is None or label in n.attrs["Labels"])]


class _Images:
    def __init__(self, client):
        self.client = client

    def build(self, **kwargs):
        if self.client.down:
            raise requests.exceptions.ConnectionError("refused")
        if self.client.build_error:
            raise self.client.build_error
        self.client.built.append(kwargs)
        return object(), []

    def get(self, image):
        if image in self.client.missing:
            raise ImageNotFound("missing")
        return object()

    def pull(self, image):
        if image in self.client.unpullable:
            raise NotFound("pull access denied")
        self.client.pulled.append(image)
        self.client.missing.discard(image)

    def remove(self, image, force=False):
        if image in self.client.removed_images:
            raise ImageNotFound("gone")
        self.client.removed_images.append(image)


class _Api:
    def create_endpoint_config(self, aliases=None):
        return {"Aliases": aliases}


def backend(client, results_network="garage_default", cpu_sets=None) -> DockerBackend:
    return DockerBackend("garage/sandbox-harness:dev", results_network, client=client, cpu_sets=cpu_sets)


# --- build ---------------------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_an_image_is_built_from_the_variant_s_folder():
    client = Client()

    await backend(client).build(Path("/work/sandboxA/services/orders"), "docker/Dockerfile", "garage-sandbox/x:1")

    assert client.built == [{"path": "/work/sandboxA/services/orders", "dockerfile": "docker/Dockerfile",
                             "tag": "garage-sandbox/x:1", "rm": True, "forcerm": True, "labels": {LABEL: "image"}}]


@pytest.mark.asyncio
async def test_a_failed_build_gives_its_last_line_as_the_reason():
    log = [{"stream": "Step 3/5 : RUN pip install -r requirements.txt\n"},
           {"stream": "ERROR: No matching distribution found for fastapi==99\n"}, {"error": "returned a non-zero code: 1"}]
    client = Client(build_error=BuildError("returned a non-zero code: 1", iter(log)))

    with pytest.raises(BuildFailed, match="^returned a non-zero code: 1$"):
        await backend(client).build(Path("/w"), "Dockerfile", "x:1")


@pytest.mark.asyncio
async def test_a_build_the_engine_refuses_is_a_failed_build():
    refused = requests.Response()
    refused.status_code, refused.url, refused.reason = 400, "http://docker/build", "Bad Request"
    client = Client(build_error=APIError("400 Client Error", response=refused,
                                         explanation="Cannot locate specified Dockerfile: Dockerfile"))

    with pytest.raises(BuildFailed, match="Dockerfile"):
        await backend(client).build(Path("/w"), "Dockerfile", "x:1")


@pytest.mark.asyncio
async def test_an_engine_that_cannot_be_reached_is_unavailable():
    with pytest.raises(BackendUnavailable):
        await backend(Client(down=True)).build(Path("/w"), "Dockerfile", "x:1")


# --- start ---------------------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_sandbox_starts_dependencies_seed_tests_app_then_the_harness_on_its_own_network():
    client = Client(missing_images={"postgres:16"})

    ref = await backend(client).start(spec(), diagnosis_id=DIAGNOSIS)

    assert ref == REF
    network = client.networks_made[REF]
    assert network.kwargs["driver"] == "bridge" and network.kwargs["internal"] is True
    assert network.kwargs["labels"][LABEL] == REF  # Check LABEL is present and correct
    assert client.pulled == ["postgres:16"]
    starts = [name for kind, name, *_ in client.events if kind == "start"]
    assert starts == [f"{REF}-db", f"{REF}-db-wait", f"{REF}-seed", f"{REF}-tests", f"{REF}-app", f"{REF}-harness"]
    for name in starts:
        made = client.containers_made[name].kwargs
        assert made["network"] == REF and LABEL in made["labels"] and made["labels"][LABEL] == REF
        assert "no-new-privileges" in made["security_opt"]
    db = client.containers_made[f"{REF}-db"].kwargs
    assert (db["networking_config"], db["environment"]) == ({REF: {"Aliases": ["db"]}}, {"POSTGRES_PASSWORD": "app"})


@pytest.mark.asyncio
async def test_the_user_s_code_runs_with_no_capabilities_and_fixed_limits():
    client = Client()

    await backend(client).start(spec(), diagnosis_id=DIAGNOSIS)

    for role in ("seed", "tests", "app"):
        made = client.containers_made[f"{REF}-{role}"]
        assert made.image == "garage-sandbox/abc-sandboxa:1"
        assert (made.kwargs["cap_drop"], made.kwargs["security_opt"]) == (["ALL"], ["no-new-privileges"])
        assert made.kwargs["environment"] == TARGET["env"]
    app = client.containers_made[f"{REF}-app"].kwargs
    assert (app["mem_limit"], app["nano_cpus"], app["pids_limit"]) == ("2g", 1_000_000_000, 512)
    assert app["networking_config"] == {REF: {"Aliases": ["app"]}}
    assert client.containers_made[f"{REF}-seed"].kwargs["command"] == ["python", "-m", "app.seed"]
    assert client.containers_made[f"{REF}-tests"].removed and client.containers_made[f"{REF}-seed"].removed


@pytest.mark.asyncio
async def test_the_harness_gets_the_workload_and_can_reach_the_diagnosis_service():
    client = Client(exit_codes={"tests": 3})

    await backend(client).start(spec(), diagnosis_id=DIAGNOSIS)

    harness = client.containers_made[f"{REF}-harness"]
    assert harness.image == "garage/sandbox-harness:dev"
    env = harness.kwargs["environment"]
    assert env["TARGET_URL"] == "http://app:8000" and env["HEALTH_PATH"] == "/health"
    assert (env["SEEDS"], env["DURATION_SECONDS"], env["VIRTUAL_USERS"], env["VARIANT_ID"]) == ("7,8,9", "60", "10",
                                                                                                 "sandboxA")
    assert env["WARMUP_SECONDS"] == "10"
    assert env["TESTS_EXIT_CODE"] == "3"
    assert env["REQUESTS_JSON"] == '[{"method": "GET", "path": "/orders", "expectStatus": 200}]'
    assert (env["METRICS_JSON"], env["GATE_JSON"]) == ('["latencyP95"]', '[{"type": "testsPass"}]')
    assert env["RESULTS_URL"] == spec().results_url and env["RESULTS_TOKEN"] == SECRET
    connect = ("connect", "garage_default", f"{REF}-harness")
    assert client.events.index(connect) < client.events.index(("start", f"{REF}-harness"))


@pytest.mark.asyncio
async def test_the_results_credential_is_only_in_the_harness_environment():
    client = Client()

    await backend(client).start(spec(), diagnosis_id=DIAGNOSIS)

    for name, container in client.containers_made.items():
        visible = repr({k: v for k, v in container.kwargs.items() if k != "environment"}) + name
        assert SECRET not in visible
        if not name.endswith("-harness"):
            assert SECRET not in repr(container.kwargs.get("environment"))


@pytest.mark.asyncio
async def test_without_a_results_network_the_harness_reaches_the_host():
    client = Client()

    await backend(client, results_network=None).start(spec(), diagnosis_id=DIAGNOSIS)

    assert client.networks_made["bridge"].connected == [f"{REF}-harness"]
    assert client.containers_made[f"{REF}-harness"].kwargs["extra_hosts"] == {"host.docker.internal": "host-gateway"}


@pytest.mark.asyncio
async def test_without_tests_seed_or_dependencies_only_the_app_and_harness_start():
    client = Client()
    bare = {k: v for k, v in TARGET.items() if k not in ("seedCommand", "testCommand", "dependencies")}

    await backend(client).start(spec(bare), diagnosis_id=DIAGNOSIS)

    assert [n for kind, n, *_ in client.events if kind == "start"] == [f"{REF}-app", f"{REF}-harness"]
    assert "TESTS_EXIT_CODE" not in client.containers_made[f"{REF}-harness"].kwargs["environment"]


@pytest.mark.parametrize("client, reason", [
    (Client(exit_codes={"seed": 2}), "the seed command exited with 2"),
    (Client(exit_codes={"db": 0, "wait": 1}), "the dependency db did not open port 5432 within 60 s"),
    (Client(missing_images={"postgres:16"}, unpullable={"postgres:16"}), "the image postgres:16 could not be pulled"),
], ids=["seed fails", "dependency never ready", "dependency image missing"])
@pytest.mark.asyncio
async def test_a_sandbox_that_cannot_start_says_why_and_leaves_nothing_behind(client, reason):
    with pytest.raises(StartFailed, match=f"^{reason}$"):
        await backend(client).start(spec(), diagnosis_id=DIAGNOSIS)

    assert all(container.removed for container in client.containers_made.values())
    assert client.networks_made[REF].removed


@pytest.mark.asyncio
async def test_an_engine_that_goes_away_while_starting_is_unavailable():
    with pytest.raises(BackendUnavailable):
        await backend(Client(down=True)).start(spec(), diagnosis_id=DIAGNOSIS)


# --- finished, stop, remove_image ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_sandbox_is_finished_once_its_harness_has_exited():
    client = Client()
    docker = backend(client)
    ref = await docker.start(spec(), diagnosis_id=DIAGNOSIS)

    assert await docker.finished(ref) is False
    client.containers_made[f"{REF}-harness"].status = "exited"
    assert await docker.finished(ref) is True


@pytest.mark.asyncio
async def test_stopping_removes_every_container_and_the_network_and_can_be_repeated():
    client = Client()
    docker = backend(client)
    ref = await docker.start(spec(), diagnosis_id=DIAGNOSIS)

    await docker.stop(ref)
    await docker.stop(ref)

    assert all(container.removed for container in client.containers_made.values())
    assert client.networks_made[REF].removed
    assert await docker.finished(ref) is True


@pytest.mark.asyncio
async def test_stop_all_removes_every_sandbox_but_nothing_else():
    client = Client()
    docker = backend(client)
    first = await docker.start(spec(), diagnosis_id=DIAGNOSIS)
    other = DockerBackend("garage/sandbox-harness:dev", "garage_default", client=client)
    second = await other.start(ExecutionSpec(**{**spec().__dict__, "execution_id": UUID(int=7)}), diagnosis_id=DIAGNOSIS)
    orphan = client.networks.create("garage-orphan", driver="bridge", internal=True, labels={LABEL: "garage-orphan"})
    stray = client.create("python:3.13", name="garage-gone-app", labels={LABEL: "garage-gone"})  # its network is gone
    unrelated = client.create("redis:7", name="not-a-sandbox", labels={"other": "x"})
    shared = client.networks.create("garage-sandbox-results", driver="bridge")

    await docker.stop_all()

    assert first != second
    assert all(c.removed for c in client.containers_made.values() if LABEL in c.labels)
    assert client.networks_made[first].removed and client.networks_made[second].removed and orphan.removed
    assert stray.removed
    assert not unrelated.removed and not shared.removed


@pytest.mark.asyncio
async def test_removing_an_image_that_is_already_gone_is_fine():
    client = Client()
    docker = backend(client)

    await docker.remove_image("x:1")
    await docker.remove_image("x:1")

    assert client.removed_images == ["x:1"]


# --- CPU pinning ---------------------------------------------------------------------------------


def limits(client, role: str) -> dict:
    made = client.containers_made[f"{REF}-{role}"].kwargs
    return {key: made.get(key) for key in ("cpuset_cpus", "nano_cpus")}


@pytest.mark.asyncio
async def test_measured_containers_get_dedicated_cores_instead_of_a_cpu_quota():
    client = Client()

    await backend(client, cpu_sets=CpuSets(app="2", harness="3-4", dependencies="5")).start(spec(), diagnosis_id=DIAGNOSIS)

    assert limits(client, "app") == {"cpuset_cpus": "2", "nano_cpus": None}
    assert limits(client, "harness") == {"cpuset_cpus": "3-4", "nano_cpus": None}
    assert limits(client, "db") == {"cpuset_cpus": "5", "nano_cpus": None}
    assert limits(client, "seed")["nano_cpus"] == 1_000_000_000  # not measured, so a quota is enough
    assert limits(client, "app") | {"mem": client.containers_made[f"{REF}-app"].kwargs["mem_limit"]} == {
        "cpuset_cpus": "2", "nano_cpus": None, "mem": "2g"}


@pytest.mark.parametrize("cpus, expected", [(10, "2"), (6, "2"), (5, None), (4, "2"), (3, None)])
@pytest.mark.asyncio
async def test_auto_pins_cores_only_for_the_engine_sizes_it_has_a_layout_for(cpus, expected):
    client = Client(cpus=cpus)

    await backend(client, cpu_sets=AUTO).start(spec(), diagnosis_id=DIAGNOSIS)

    assert limits(client, "app")["cpuset_cpus"] == expected
    assert (limits(client, "app")["nano_cpus"] is None) == (expected is not None)


@pytest.mark.asyncio
async def test_a_four_core_engine_gives_core_zero_to_the_engine_and_one_core_to_each_measured_role():
    client = Client(cpus=4)

    await backend(client, cpu_sets=AUTO).start(spec(), diagnosis_id=DIAGNOSIS)

    assert limits(client, "db")["cpuset_cpus"] == "1"
    assert limits(client, "app")["cpuset_cpus"] == "2"
    assert limits(client, "harness")["cpuset_cpus"] == "3"


@pytest.mark.asyncio
async def test_a_larger_engine_keeps_the_wider_layout():
    client = Client(cpus=8)

    await backend(client, cpu_sets=AUTO).start(spec(), diagnosis_id=DIAGNOSIS)

    assert [limits(client, role)["cpuset_cpus"] for role in ("db", "app", "harness")] == ["5", "2", "3-4"]


@pytest.mark.asyncio
async def test_without_cpu_sets_every_container_gets_a_quota():
    client = Client()

    await backend(client).start(spec(), diagnosis_id=DIAGNOSIS)

    assert limits(client, "app") == {"cpuset_cpus": None, "nano_cpus": 1_000_000_000}
    assert limits(client, "harness") == {"cpuset_cpus": None, "nano_cpus": 500_000_000}
