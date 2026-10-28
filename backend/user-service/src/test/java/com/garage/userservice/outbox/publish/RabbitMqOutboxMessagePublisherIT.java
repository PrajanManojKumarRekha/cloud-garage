package com.garage.userservice.outbox.publish;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.UUID;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.DirectExchange;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.rabbit.connection.CachingConnectionFactory;
import org.springframework.amqp.rabbit.core.RabbitAdmin;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.testcontainers.containers.RabbitMQContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.utility.DockerImageName;

@Testcontainers(disabledWithoutDocker = true)
class RabbitMqOutboxMessagePublisherIT {

  private static final String EXCHANGE = "garage.account-deletion.test";
  private static final String QUEUE = "account-deletion-test";
  private static final String ROUTING_KEY = "account.deletion.requested";

  @Container
  static final RabbitMQContainer RABBITMQ =
      new RabbitMQContainer(DockerImageName.parse("rabbitmq:4.1-management-alpine"));

  private static CachingConnectionFactory connectionFactory;
  private static RabbitTemplate rabbitTemplate;

  @BeforeAll
  static void configureRabbitMq() {
    connectionFactory =
        new CachingConnectionFactory(RABBITMQ.getHost(), RABBITMQ.getAmqpPort());
    connectionFactory.setUsername(RABBITMQ.getAdminUsername());
    connectionFactory.setPassword(RABBITMQ.getAdminPassword());

    RabbitAdmin rabbitAdmin = new RabbitAdmin(connectionFactory);
    DirectExchange exchange = new DirectExchange(EXCHANGE, true, false);
    Queue queue = new Queue(QUEUE, true, false, false);
    rabbitAdmin.declareExchange(exchange);
    rabbitAdmin.declareQueue(queue);
    rabbitAdmin.declareBinding(BindingBuilder.bind(queue).to(exchange).with(ROUTING_KEY));

    rabbitTemplate = new RabbitTemplate(connectionFactory);
    rabbitTemplate.setReceiveTimeout(Duration.ofSeconds(5).toMillis());
  }

  @AfterAll
  static void closeConnectionFactory() {
    if (connectionFactory != null) {
      connectionFactory.destroy();
    }
  }

  @Test
  void publishesDeletionEventToBoundQueue() {
    UUID jobId = UUID.fromString("87fa9df5-1d54-46c9-b403-24ad50591b42");
    String eventType = "garage.account.deletion.requested.v1";
    String payload = "{\"schemaVersion\":1}";
    RabbitMqOutboxMessagePublisher publisher =
        new RabbitMqOutboxMessagePublisher(rabbitTemplate, EXCHANGE, ROUTING_KEY);

    publisher.publish(new OutboxMessage(jobId, eventType, payload));

    Message received = rabbitTemplate.receive(QUEUE);
    assertThat(received).isNotNull();
    assertThat(new String(received.getBody(), StandardCharsets.UTF_8)).isEqualTo(payload);
    assertThat(received.getMessageProperties().getMessageId()).isEqualTo(jobId.toString());
    assertThat(received.getMessageProperties().getType()).isEqualTo(eventType);
    assertThat(received.getMessageProperties().getContentType()).isEqualTo("application/json");
    assertThat(received.getMessageProperties().getDeliveryMode())
        .isEqualTo(MessageDeliveryMode.PERSISTENT);
  }
}
