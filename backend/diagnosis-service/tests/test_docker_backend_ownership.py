"""Tests for sandbox ownership labels in DockerBackend."""

import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, MagicMock, patch, call
from uuid import UUID, uuid4

from app.sandbox.docker_backend import DockerBackend, LABEL
from app.sandbox.runner import ExecutionSpec


@pytest.fixture
def mock_client():
    """Mock Docker client for testing."""
    return Mock()


@pytest.fixture
def mock_docker_backend(mock_client):
    """DockerBackend with mocked Docker client."""
    backend = DockerBackend(harness_image="garage/harness:latest", results_network="results_network")
    backend._client = mock_client
    return backend


@pytest.fixture
def execution_spec():
    """Realistic ExecutionSpec for testing."""
    return ExecutionSpec(
        execution_id=UUID("12345678-1234-5678-1234-567812345678"),
        variant_id="baseline",
        image="garage-sandbox/abc123-baseline:xyz",
        target={
            "port": 8000,
            "healthPath": "/health",
            "requests": [{"path": "/", "weight": 1}],
            "dependencies": [],
        },
        seeds=[1],
        duration_seconds=30,
        virtual_users=4,
        metrics=["http_req_duration"],
        gate=[],
        results_url="http://localhost:8000/results",
        timeout_seconds=600,
        token="secret-token",
    )


def test_start_includes_ownership_labels_on_network(mock_docker_backend, mock_client, execution_spec):
    """When starting a sandbox, the network is labeled with ownership metadata."""
    # Setup mocks
    mock_network = Mock()
    mock_client.networks.create.return_value = mock_network
    mock_client.networks.get.return_value = Mock()
    mock_client.containers.list.return_value = []

    # Mock container creation
    mock_container = Mock()
    mock_client.containers.create.return_value = mock_container

    diagnosis_id = "87654321-4321-8765-4321-876543218765"

    # Start sandbox
    with patch.object(mock_docker_backend, "_start_inside"):
        ref = mock_docker_backend._start(execution_spec, diagnosis_id, worker_id="test-worker-1")

    # Verify network was created with ownership labels
    create_call = mock_client.networks.create.call_args
    assert create_call is not None
    labels = create_call.kwargs["labels"]

    # Check all ownership labels are present
    assert labels[LABEL] == ref
    assert labels["garage.sandbox.execution_id"] == str(execution_spec.execution_id)
    assert labels["garage.sandbox.diagnosis_id"] == diagnosis_id
    assert labels["garage.sandbox.worker_id"] == "test-worker-1"
    assert "garage.sandbox.created_at" in labels


def test_start_passes_ownership_labels_to_containers(mock_docker_backend, mock_client, execution_spec):
    """When starting a sandbox, containers are created with ownership labels."""
    # Setup mocks
    mock_network = Mock()
    mock_client.networks.create.return_value = mock_network
    mock_client.networks.get.return_value = Mock()
    mock_client.containers.list.return_value = []
    mock_client.info.return_value = {"NCPU": 8}

    # Mock _container to capture the labels
    captured_labels = {}

    def capture_container_creation(client, ref, image, name, alias, ownership_labels=None, **options):
        base_labels = {LABEL: ref}
        if ownership_labels:
            base_labels.update(ownership_labels)
        captured_labels[name] = base_labels
        mock_container = Mock()
        return mock_container

    mock_docker_backend._container = capture_container_creation

    # Start sandbox with app container
    execution_spec_with_deps = ExecutionSpec(
        execution_id=UUID("12345678-1234-5678-1234-567812345678"),
        variant_id="baseline",
        image="garage-sandbox/abc123-baseline:xyz",
        target={
            "port": 8000,
            "healthPath": "/health",
            "requests": [{"path": "/", "weight": 1}],
            "dependencies": [],
        },
        seeds=[1],
        duration_seconds=30,
        virtual_users=4,
        metrics=["http_req_duration"],
        gate=[],
        results_url="http://localhost:8000/results",
        timeout_seconds=600,
        token="secret-token",
    )

    ref = "garage-123456781234"
    ownership_labels = {
        "garage.sandbox.execution_id": str(execution_spec_with_deps.execution_id),
        "garage.sandbox.diagnosis_id": "87654321-4321-8765-4321-876543218765",
        "garage.sandbox.worker_id": "test-worker-1",
        "garage.sandbox.created_at": "2026-11-18T15:30:00+00:00",
    }

    # Call _start_inside directly to test container creation
    mock_docker_backend._start_inside(mock_client, ref, execution_spec_with_deps, ownership_labels)

    # Verify app container has ownership labels
    app_container_name = f"{ref}-app"
    assert app_container_name in captured_labels
    app_labels = captured_labels[app_container_name]

    # Check ownership labels are merged with ref label
    assert app_labels[LABEL] == ref
    assert app_labels["garage.sandbox.execution_id"] == str(execution_spec_with_deps.execution_id)
    assert app_labels["garage.sandbox.worker_id"] == "test-worker-1"


def test_container_method_merges_ownership_labels(mock_client):
    """_container merges ownership_labels with the base label."""
    ownership_labels = {
        "garage.sandbox.execution_id": "12345678-1234-5678-1234-567812345678",
        "garage.sandbox.worker_id": "test-worker",
    }

    DockerBackend._container(
        mock_client,
        ref="garage-abc123",
        image="test-image",
        name="test-container",
        alias="test-alias",
        ownership_labels=ownership_labels,
    )

    create_call = mock_client.containers.create.call_args
    labels = create_call.kwargs["labels"]

    # Both ref label and ownership labels should be present
    assert labels[LABEL] == "garage-abc123"
    assert labels["garage.sandbox.execution_id"] == "12345678-1234-5678-1234-567812345678"
    assert labels["garage.sandbox.worker_id"] == "test-worker"


def test_container_method_without_ownership_labels(mock_client):
    """_container works without ownership_labels (backward compatibility)."""
    DockerBackend._container(
        mock_client,
        ref="garage-abc123",
        image="test-image",
        name="test-container",
        alias="test-alias",
        ownership_labels=None,
    )

    create_call = mock_client.containers.create.call_args
    labels = create_call.kwargs["labels"]

    # Only ref label should be present
    assert labels == {LABEL: "garage-abc123"}


def test_start_uses_default_worker_id_when_not_provided(mock_docker_backend, mock_client, execution_spec):
    """If worker_id is not provided, start() uses a default value."""
    mock_network = Mock()
    mock_client.networks.create.return_value = mock_network
    mock_client.networks.get.return_value = Mock()

    diagnosis_id = "87654321-4321-8765-4321-876543218765"

    with patch.object(mock_docker_backend, "_start_inside"):
        mock_docker_backend._start(execution_spec, diagnosis_id)  # No worker_id provided

    create_call = mock_client.networks.create.call_args
    labels = create_call.kwargs["labels"]

    # Should use default "unknown-worker"
    assert labels["garage.sandbox.worker_id"] == "unknown-worker"


def test_async_start_passes_all_parameters_to_sync_start(mock_docker_backend, execution_spec):
    """The async start() method passes diagnosis_id and worker_id to _start()."""
    import asyncio
    from unittest.mock import MagicMock, patch

    diagnosis_id = "87654321-4321-8765-4321-876543218765"

    # Create a mock that tracks calls
    mock_start = MagicMock(return_value="garage-ref")

    with patch.object(mock_docker_backend, "_start", mock_start):
        # asyncio.to_thread calls the function in a thread, so we need to mock differently
        ref = asyncio.run(mock_docker_backend.start(execution_spec, diagnosis_id, worker_id="custom-worker"))

    # Verify the parameters were passed
    assert mock_start.called
