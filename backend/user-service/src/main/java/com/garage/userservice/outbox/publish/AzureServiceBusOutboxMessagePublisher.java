package com.garage.userservice.outbox.publish;

import com.azure.messaging.servicebus.ServiceBusMessage;
import com.azure.messaging.servicebus.ServiceBusSenderClient;

final class AzureServiceBusOutboxMessagePublisher implements OutboxMessagePublisher {

  private static final String JSON_CONTENT_TYPE = "application/json";

  private final ServiceBusSenderClient sender;

  AzureServiceBusOutboxMessagePublisher(ServiceBusSenderClient sender) {
    this.sender = sender;
  }

  @Override
  public void publish(OutboxMessage message) {
    ServiceBusMessage serviceBusMessage =
        new ServiceBusMessage(message.payload())
            .setMessageId(message.messageId().toString())
            .setSubject(message.eventType())
            .setContentType(JSON_CONTENT_TYPE);
    sender.sendMessage(serviceBusMessage);
  }
}
