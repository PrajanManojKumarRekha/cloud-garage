"""Focused tests for the optional Diagnosis Service Bus transport."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.jobs.messages import JobMessage
from app.jobs.service_bus import (
    ServiceBusJobDispatcher,
    ServiceBusJobWorker,
    create_service_bus_client,
)


def _settings(**overrides):
    values = {
        "app_name": "diagnosis-service-test",
        "environment": "dev-local",
        "gemini_api_key": "test-only-gemini",
        "openai_api_key": "test-only-openai",
        "service_bus_connection_string": None,
        "service_bus_namespace": None,
        "service_bus_queue_name": "diagnosis-jobs",
        "service_bus_concurrency": 1,
        "service_bus_lock_renewal_seconds": 3600,
    }
    values.update(overrides)
    return Settings(**values)


def test_service_bus_is_opt_in_and_connection_string_is_local_only():
    assert _settings().service_bus_enabled is False
    assert (
        _settings(
            service_bus_connection_string="local-emulator-value"
        ).service_bus_enabled
        is True
    )
    assert (
        _settings(
            service_bus_namespace="diagnosis.servicebus.windows.net"
        ).service_bus_enabled
        is True
    )

    with pytest.raises(ValidationError, match="only allowed in dev-local"):
        _settings(
            environment="prod", service_bus_connection_string="local-emulator-value"
        )
    with pytest.raises(
        ValidationError, match="either a Service Bus connection string or namespace"
    ):
        _settings(
            service_bus_connection_string="local-emulator-value",
            service_bus_namespace="diagnosis.servicebus.windows.net",
        )


def test_service_bus_queue_and_concurrency_load_from_environment(monkeypatch):
    monkeypatch.delenv("DIAGNOSIS_SERVICE_BUS_CONNECTION_STRING", raising=False)
    monkeypatch.delenv("DIAGNOSIS_SERVICE_BUS_NAMESPACE", raising=False)
    monkeypatch.setenv("DIAGNOSIS_SERVICE_BUS_QUEUE_NAME", "custom-diagnosis-jobs")
    monkeypatch.setenv("DIAGNOSIS_SERVICE_BUS_CONCURRENCY", "3")
    monkeypatch.setenv("DIAGNOSIS_SERVICE_BUS_LOCK_RENEWAL_SECONDS", "1800")

    settings = Settings(
        _env_file=None,
        app_name="diagnosis-service-test",
        environment="dev-local",
        gemini_api_key="test-only-gemini",
        openai_api_key="test-only-openai",
    )

    assert settings.service_bus_queue_name == "custom-diagnosis-jobs"
    assert settings.service_bus_concurrency == 3
    assert settings.service_bus_lock_renewal_seconds == 1800


def test_service_bus_client_uses_configured_authentication(monkeypatch):
    from app.jobs import service_bus

    calls = []
    namespace_clients = []

    class FakeClient:
        @classmethod
        def from_connection_string(cls, connection_string):
            calls.append(("connection", connection_string))
            return "emulator-client"

        def __init__(self, *, fully_qualified_namespace, credential):
            calls.append(("namespace", fully_qualified_namespace, credential))
            namespace_clients.append(self)

    credential = object()
    monkeypatch.setattr(service_bus, "ServiceBusClient", FakeClient)
    monkeypatch.setattr(service_bus, "DefaultAzureCredential", lambda: credential)

    local_client, local_credential = create_service_bus_client(
        _settings(service_bus_connection_string="local-emulator-value")
    )
    azure_client, azure_credential = create_service_bus_client(
        _settings(service_bus_namespace="diagnosis.servicebus.windows.net")
    )

    assert (local_client, local_credential) == ("emulator-client", None)
    assert azure_client is namespace_clients[0]
    assert azure_credential is credential
    assert calls == [
        ("connection", "local-emulator-value"),
        ("namespace", "diagnosis.servicebus.windows.net", credential),
    ]


class FakeSender:
    def __init__(self, send):
        self.send = send

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return None

    async def send_messages(self, message):
        await self.send(message)


class FakeClient:
    def __init__(self, send):
        self.send = send
        self.sent = []

    def get_queue_sender(self, *, queue_name):
        async def record(message):
            self.sent.append((queue_name, message))
            await self.send(message)

        return FakeSender(record)


@pytest.mark.asyncio
async def test_dispatcher_publishes_the_existing_message_contract(monkeypatch):
    from app.jobs import service_bus

    class CapturedMessage:
        def __init__(self, body, **kwargs):
            self.body = body
            self.message_id = kwargs["message_id"]

    monkeypatch.setattr(service_bus, "ServiceBusMessage", CapturedMessage)
    send = AsyncMock()
    client = FakeClient(send)
    message = JobMessage(uuid4(), uuid4(), "draftSpec")
    dispatcher = ServiceBusJobDispatcher(client, "diagnosis-jobs", SimpleNamespace())

    await dispatcher.publish(message)

    queue_name, published = client.sent[0]
    assert queue_name == "diagnosis-jobs"
    assert published.message_id == str(message.job_id)
    assert json.loads(published.body) == message.to_dict()
    assert dispatcher._published_job_ids == {message.job_id}


@pytest.mark.asyncio
async def test_dispatcher_retries_failed_publication_from_persisted_pending_jobs():
    message = JobMessage(uuid4(), uuid4(), "runExperiment")
    send = AsyncMock(side_effect=[RuntimeError("unavailable"), None])
    client = FakeClient(send)
    runner = SimpleNamespace(pending_messages=lambda: [message])
    dispatcher = ServiceBusJobDispatcher(client, "diagnosis-jobs", runner)

    await dispatcher.recover_pending()
    assert dispatcher._published_job_ids == set()
    await dispatcher.recover_pending()

    assert send.await_count == 2
    assert dispatcher._published_job_ids == {message.job_id}


class FakeReceiver:
    def __init__(self):
        self.completed = []
        self.abandoned = []
        self.dead_lettered = []
        self.complete_message = AsyncMock(side_effect=self.completed.append)
        self.abandon_message = AsyncMock(side_effect=self.abandoned.append)
        self.dead_letter_message = AsyncMock(side_effect=self._dead_letter)

    def _dead_letter(self, message, **kwargs):
        self.dead_lettered.append((message, kwargs))


class FakeReceivedMessage:
    def __init__(self, body):
        self.body = body


@pytest.mark.asyncio
async def test_worker_completes_terminal_jobs_and_abandons_nonterminal_jobs():
    receiver = FakeReceiver()
    execute = AsyncMock(
        side_effect=[
            SimpleNamespace(status="COMPLETED"),
            SimpleNamespace(status="RUNNING"),
        ]
    )
    worker = ServiceBusJobWorker(None, "diagnosis-jobs", execute, 1, 3600)
    message = JobMessage(uuid4(), uuid4(), "draftSpec")
    received = FakeReceivedMessage(json.dumps(message.to_dict()).encode())

    await worker._process_message(receiver, received)
    await worker._process_message(receiver, received)

    assert receiver.completed == [received]
    assert receiver.abandoned == [received]
    assert receiver.dead_lettered == []


@pytest.mark.asyncio
async def test_worker_dead_letters_invalid_messages_and_abandons_transient_failures():
    receiver = FakeReceiver()
    execute = AsyncMock(side_effect=RuntimeError("database temporarily unavailable"))
    worker = ServiceBusJobWorker(None, "diagnosis-jobs", execute, 1, 3600)

    await worker._process_message(receiver, FakeReceivedMessage(b"not-json"))
    valid = JobMessage(uuid4(), uuid4(), "draftSpec")
    received = FakeReceivedMessage(json.dumps(valid.to_dict()).encode())
    await worker._process_message(receiver, received)

    assert len(receiver.dead_lettered) == 1
    assert receiver.dead_lettered[0][1]["reason"] == "InvalidDiagnosisJob"
    assert receiver.abandoned == [received]
    execute.assert_awaited_once_with(valid)


@pytest.mark.asyncio
async def test_worker_dead_letters_messages_for_unknown_persisted_jobs():
    receiver = FakeReceiver()
    execute = AsyncMock(side_effect=RuntimeError("should not be called"))
    worker = ServiceBusJobWorker(None, "diagnosis-jobs", execute, 1, 3600)
    received = FakeReceivedMessage(
        json.dumps(JobMessage(uuid4(), uuid4(), "runExperiment").to_dict()).encode()
    )

    # JobRefused is raised by the runner when the job ID/diagnosis ID pair is not persisted.
    from app.jobs.runner import JobRefused

    execute.side_effect = JobRefused("unknown job")

    await worker._process_message(receiver, received)

    assert len(receiver.dead_lettered) == 1
    execute.assert_awaited_once()
