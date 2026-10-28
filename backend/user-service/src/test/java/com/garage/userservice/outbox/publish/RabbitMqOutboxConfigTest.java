package com.garage.userservice.outbox.publish;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.DirectExchange;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;

class RabbitMqOutboxConfigTest {

  private final ApplicationContextRunner contextRunner =
      new ApplicationContextRunner()
          .withUserConfiguration(RabbitMqOutboxConfig.class)
          .withBean(RabbitTemplate.class, () -> org.mockito.Mockito.mock(RabbitTemplate.class))
          .withPropertyValues(
              "garage.account-deletion.outbox.rabbitmq.exchange=garage.account-deletion",
              "garage.account-deletion.outbox.rabbitmq.queue-name=account-deletion",
              "garage.account-deletion.outbox.rabbitmq.routing-key=account.deletion.requested");

  @Test
  void createsDurableTopologyAndPublisherForEnabledRabbitMqProvider() {
    contextRunner
        .withPropertyValues(
            "garage.account-deletion.outbox.enabled=true",
            "garage.account-deletion.outbox.provider=rabbitmq")
        .run(
            context -> {
              assertThat(context).hasSingleBean(OutboxMessagePublisher.class);
              assertThat(context.getBean(OutboxMessagePublisher.class))
                  .isInstanceOf(RabbitMqOutboxMessagePublisher.class);

              DirectExchange exchange = context.getBean(DirectExchange.class);
              assertThat(exchange.getName()).isEqualTo("garage.account-deletion");
              assertThat(exchange.isDurable()).isTrue();
              assertThat(exchange.isAutoDelete()).isFalse();

              Queue queue = context.getBean(Queue.class);
              assertThat(queue.getName()).isEqualTo("account-deletion");
              assertThat(queue.isDurable()).isTrue();
              assertThat(queue.isExclusive()).isFalse();
              assertThat(queue.isAutoDelete()).isFalse();

              Binding binding = context.getBean(Binding.class);
              assertThat(binding.getExchange()).isEqualTo(exchange.getName());
              assertThat(binding.getDestination()).isEqualTo(queue.getName());
              assertThat(binding.getRoutingKey()).isEqualTo("account.deletion.requested");
            });
  }

  @Test
  void staysInactiveWhenPublishingIsDisabled() {
    contextRunner
        .withPropertyValues(
            "garage.account-deletion.outbox.enabled=false",
            "garage.account-deletion.outbox.provider=rabbitmq")
        .run(
            context -> {
              assertThat(context).doesNotHaveBean(OutboxMessagePublisher.class);
              assertThat(context).doesNotHaveBean(DirectExchange.class);
              assertThat(context).doesNotHaveBean(Queue.class);
              assertThat(context).doesNotHaveBean(Binding.class);
            });
  }

  @Test
  void staysInactiveForAzureProvider() {
    contextRunner
        .withPropertyValues(
            "garage.account-deletion.outbox.enabled=true",
            "garage.account-deletion.outbox.provider=azure")
        .run(context -> assertThat(context).doesNotHaveBean(OutboxMessagePublisher.class));
  }
}
