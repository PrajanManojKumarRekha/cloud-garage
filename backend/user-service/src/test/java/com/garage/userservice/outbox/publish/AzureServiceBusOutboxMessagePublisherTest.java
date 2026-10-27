package com.garage.userservice.outbox.publish;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.verify;

import com.azure.messaging.servicebus.ServiceBusMessage;
import com.azure.messaging.servicebus.ServiceBusSenderClient;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.mockito.Mockito;

class AzureServiceBusOutboxMessagePublisherTest {

  @Test
  void mapsOutboxEnvelopeToServiceBusMessage() {
    ServiceBusSenderClient sender = Mockito.mock(ServiceBusSenderClient.class);
    AzureServiceBusOutboxMessagePublisher publisher =
        new AzureServiceBusOutboxMessagePublisher(sender);
    UUID jobId = UUID.fromString("87fa9df5-1d54-46c9-b403-24ad50591b42");

    publisher.publish(
        new OutboxMessage(jobId, "garage.account.deletion.requested.v1", "{\"schemaVersion\":1}"));

    ArgumentCaptor<ServiceBusMessage> captor = ArgumentCaptor.forClass(ServiceBusMessage.class);
    verify(sender).sendMessage(captor.capture());
    ServiceBusMessage message = captor.getValue();
    assertThat(message.getMessageId()).isEqualTo(jobId.toString());
    assertThat(message.getSubject()).isEqualTo("garage.account.deletion.requested.v1");
    assertThat(message.getContentType()).isEqualTo("application/json");
    assertThat(message.getBody().toString()).isEqualTo("{\"schemaVersion\":1}");
  }
}
