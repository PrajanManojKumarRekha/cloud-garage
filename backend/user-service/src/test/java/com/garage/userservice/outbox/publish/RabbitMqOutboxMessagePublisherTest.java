package com.garage.userservice.outbox.publish;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.verify;

import java.nio.charset.StandardCharsets;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.mockito.Mockito;
import org.springframework.amqp.AmqpException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.core.RabbitTemplate;

class RabbitMqOutboxMessagePublisherTest {

  private static final String EXCHANGE = "garage.account-deletion";
  private static final String ROUTING_KEY = "account.deletion.requested";
  private static final UUID JOB_ID = UUID.fromString("87fa9df5-1d54-46c9-b403-24ad50591b42");
  private static final String EVENT_TYPE = "garage.account.deletion.requested.v1";
  private static final String PAYLOAD = "{\"schemaVersion\":1}";

  @Test
  void mapsOutboxEnvelopeToPersistentRabbitMessage() {
    RabbitTemplate rabbitTemplate = Mockito.mock(RabbitTemplate.class);
    RabbitMqOutboxMessagePublisher publisher =
        new RabbitMqOutboxMessagePublisher(rabbitTemplate, EXCHANGE, ROUTING_KEY);

    publisher.publish(new OutboxMessage(JOB_ID, EVENT_TYPE, PAYLOAD));

    ArgumentCaptor<Message> messageCaptor = ArgumentCaptor.forClass(Message.class);
    verify(rabbitTemplate)
        .send(Mockito.eq(EXCHANGE), Mockito.eq(ROUTING_KEY), messageCaptor.capture());
    Message message = messageCaptor.getValue();
    MessageProperties properties = message.getMessageProperties();
    assertThat(new String(message.getBody(), StandardCharsets.UTF_8)).isEqualTo(PAYLOAD);
    assertThat(properties.getMessageId()).isEqualTo(JOB_ID.toString());
    assertThat(properties.getType()).isEqualTo(EVENT_TYPE);
    assertThat(properties.getContentType()).isEqualTo(MessageProperties.CONTENT_TYPE_JSON);
    assertThat(properties.getContentEncoding()).isEqualTo(StandardCharsets.UTF_8.name());
    assertThat(properties.getDeliveryMode()).isEqualTo(MessageDeliveryMode.PERSISTENT);
  }

  @Test
  void propagatesBrokerFailureForOutboxRetryHandling() {
    RabbitTemplate rabbitTemplate = Mockito.mock(RabbitTemplate.class);
    RabbitMqOutboxMessagePublisher publisher =
        new RabbitMqOutboxMessagePublisher(rabbitTemplate, EXCHANGE, ROUTING_KEY);
    AmqpException failure = new AmqpException("broker unavailable");
    doThrow(failure)
        .when(rabbitTemplate)
        .send(Mockito.eq(EXCHANGE), Mockito.eq(ROUTING_KEY), Mockito.any());

    assertThatThrownBy(() -> publisher.publish(new OutboxMessage(JOB_ID, EVENT_TYPE, PAYLOAD)))
        .isSameAs(failure);
  }
}
