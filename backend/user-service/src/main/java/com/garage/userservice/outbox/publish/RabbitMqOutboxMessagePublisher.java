package com.garage.userservice.outbox.publish;

import java.nio.charset.StandardCharsets;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageBuilder;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.core.RabbitTemplate;

final class RabbitMqOutboxMessagePublisher implements OutboxMessagePublisher {

  private final RabbitTemplate rabbitTemplate;
  private final String exchangeName;
  private final String routingKey;

  RabbitMqOutboxMessagePublisher(
      RabbitTemplate rabbitTemplate, String exchangeName, String routingKey) {
    this.rabbitTemplate = rabbitTemplate;
    this.exchangeName = exchangeName;
    this.routingKey = routingKey;
  }

  @Override
  public void publish(OutboxMessage message) {
    Message rabbitMessage =
        MessageBuilder.withBody(message.payload().getBytes(StandardCharsets.UTF_8))
            .setContentType(MessageProperties.CONTENT_TYPE_JSON)
            .setContentEncoding(StandardCharsets.UTF_8.name())
            .setMessageId(message.messageId().toString())
            .setType(message.eventType())
            .setDeliveryMode(MessageDeliveryMode.PERSISTENT)
            .build();

    rabbitTemplate.send(exchangeName, routingKey, rabbitMessage);
  }
}
