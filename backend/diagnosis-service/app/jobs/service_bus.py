"""Azure Service Bus publication and consumption for persisted diagnosis jobs."""

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from uuid import UUID

from azure.core.exceptions import AzureError
from azure.identity.aio import DefaultAzureCredential
from azure.servicebus import ServiceBusMessage
from azure.servicebus.aio import AutoLockRenewer, ServiceBusClient

from app.config import Settings
from app.jobs.messages import InvalidJobMessage, JobMessage
from app.jobs.runner import JobRefused

logger = logging.getLogger(__name__)
TERMINAL_STATUSES = frozenset({"COMPLETED", "FAILED"})
INVALID_MESSAGE_REASON = "InvalidDiagnosisJob"
RECOVERY_INTERVAL_SECONDS = 5


class JobPublicationError(Exception):
    """A persisted diagnosis job could not be published to Service Bus."""


def create_service_bus_client(
    settings: Settings,
) -> tuple[ServiceBusClient, DefaultAzureCredential | None]:
    """Create an emulator connection or a passwordless namespace client from validated settings."""
    if settings.service_bus_connection_string:
        return ServiceBusClient.from_connection_string(
            settings.service_bus_connection_string.get_secret_value()
        ), None
    if not settings.service_bus_namespace:
        raise ValueError("Service Bus is enabled without an authentication setting.")
    credential = DefaultAzureCredential()
    return ServiceBusClient(
        fully_qualified_namespace=settings.service_bus_namespace,
        credential=credential,
    ), credential


class ServiceBusJobDispatcher:
    """Publish job messages and retry persisted pending jobs after transient publication failures."""

    recovery_interval_seconds = RECOVERY_INTERVAL_SECONDS

    def __init__(self, client: ServiceBusClient, queue_name: str, runner) -> None:
        self.client = client
        self.queue_name = queue_name
        self.runner = runner
        self._published_job_ids: set[UUID] = set()

    async def publish(self, message: JobMessage) -> None:
        try:
            async with self.client.get_queue_sender(
                queue_name=self.queue_name
            ) as sender:
                await sender.send_messages(
                    ServiceBusMessage(
                        json.dumps(message.to_dict()),
                        content_type="application/json",
                        message_id=str(message.job_id),
                    )
                )
        except Exception as error:
            raise JobPublicationError("Diagnosis job publication failed.") from error
        self._published_job_ids.add(message.job_id)

    async def recover_pending(self) -> None:
        """Republish persisted jobs not acknowledged by this process; duplicate delivery is safe."""
        messages = await asyncio.to_thread(self.runner.pending_messages)
        pending_job_ids = {message.job_id for message in messages}
        self._published_job_ids.intersection_update(pending_job_ids)
        for message in messages:
            if message.job_id in self._published_job_ids:
                continue
            try:
                await self.publish(message)
            except JobPublicationError as error:
                logger.warning(
                    "Diagnosis job %s remains pending after publication failure (%s).",
                    message.job_id,
                    type(error.__cause__ or error).__name__,
                )


class ServiceBusJobWorker:
    """Consume messages with PeekLock settlement and delegate diagnosis work to the existing runner."""

    def __init__(
        self,
        client: ServiceBusClient,
        queue_name: str,
        execute: Callable[[JobMessage], Awaitable[object]],
        concurrency: int,
        lock_renewal_seconds: int,
    ) -> None:
        self.client = client
        self.queue_name = queue_name
        self.execute = execute
        self.concurrency = concurrency
        self.lock_renewal_seconds = lock_renewal_seconds

    async def run_forever(self) -> None:
        await asyncio.gather(*(self._receive_loop() for _ in range(self.concurrency)))

    async def _receive_loop(self) -> None:
        while True:
            renewer = AutoLockRenewer(
                max_lock_renewal_duration=self.lock_renewal_seconds
            )
            try:
                receiver = self.client.get_queue_receiver(
                    queue_name=self.queue_name,
                    max_wait_time=5,
                )
                async with receiver:
                    while True:
                        try:
                            messages = await receiver.receive_messages(
                                max_message_count=1,
                                max_wait_time=5,
                            )
                        except (AzureError, OSError) as error:
                            logger.warning(
                                "Diagnosis Service Bus receive failed (%s); reconnecting.",
                                type(error).__name__,
                            )
                            break
                        for message in messages:
                            renewer.register(
                                receiver,
                                message,
                                max_lock_renewal_duration=self.lock_renewal_seconds,
                            )
                            await self._process_message(receiver, message)
            except asyncio.CancelledError:
                raise
            except (AzureError, OSError) as error:
                logger.warning(
                    "Diagnosis Service Bus receiver failed (%s); reconnecting.",
                    type(error).__name__,
                )
            finally:
                await renewer.close()
            await asyncio.sleep(RECOVERY_INTERVAL_SECONDS)

    async def _process_message(self, receiver, received_message) -> None:
        try:
            message = self._decode_message(received_message.body)
        except (
            InvalidJobMessage,
            ValueError,
            TypeError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ):
            await self._dead_letter(
                receiver, received_message, "The diagnosis job message is invalid."
            )
            return

        try:
            state = await self.execute(message)
        except (InvalidJobMessage, JobRefused):
            await self._dead_letter(
                receiver,
                received_message,
                "The message does not reference a valid diagnosis job.",
            )
            return
        except Exception as error:  # noqa: BLE001 - unexpected executor failures require broker redelivery
            logger.warning(
                "Diagnosis job %s execution raised (%s); yielding the message for broker redelivery.",
                message.job_id,
                type(error).__name__,
            )
            await self._abandon(receiver, received_message)
            return

        if getattr(state, "status", None) in TERMINAL_STATUSES:
            await self._complete(receiver, received_message)
        else:
            await self._abandon(receiver, received_message)

    @staticmethod
    def _decode_message(body) -> JobMessage:
        if isinstance(body, str):
            payload = body.encode("utf-8")
        elif isinstance(body, bytes):
            payload = body
        else:
            payload = b"".join(body)
        return JobMessage.from_dict(json.loads(payload))

    async def _complete(self, receiver, message) -> None:
        try:
            await receiver.complete_message(message)
        except (AzureError, OSError) as error:
            logger.warning(
                "Diagnosis job message completion failed (%s).", type(error).__name__
            )

    async def _abandon(self, receiver, message) -> None:
        try:
            await receiver.abandon_message(message)
        except (AzureError, OSError) as error:
            logger.warning(
                "Diagnosis job message abandonment failed (%s).", type(error).__name__
            )

    async def _dead_letter(self, receiver, message, description: str) -> None:
        try:
            await receiver.dead_letter_message(
                message,
                reason=INVALID_MESSAGE_REASON,
                error_description=description,
            )
        except (AzureError, OSError) as error:
            logger.warning(
                "Diagnosis job message dead-letter settlement failed (%s).",
                type(error).__name__,
            )
