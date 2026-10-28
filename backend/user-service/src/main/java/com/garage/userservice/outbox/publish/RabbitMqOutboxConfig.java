package com.garage.userservice.outbox.publish;

import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.DirectExchange;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableScheduling;

@Configuration(proxyBeanMethods = false)
@EnableScheduling
@ConditionalOnProperty(name = "garage.account-deletion.outbox.enabled", havingValue = "true")
@ConditionalOnProperty(
    name = "garage.account-deletion.outbox.provider", havingValue = "rabbitmq")
class RabbitMqOutboxConfig {

  @Bean
  DirectExchange accountDeletionExchange(
      @Value("${garage.account-deletion.outbox.rabbitmq.exchange}") String exchangeName) {
    return new DirectExchange(exchangeName, true, false);
  }

  @Bean
  Queue accountDeletionQueue(
      @Value("${garage.account-deletion.outbox.rabbitmq.queue-name}") String queueName) {
    return new Queue(queueName, true, false, false);
  }

  @Bean
  Binding accountDeletionBinding(
      DirectExchange accountDeletionExchange,
      Queue accountDeletionQueue,
      @Value("${garage.account-deletion.outbox.rabbitmq.routing-key}") String routingKey) {
    return BindingBuilder.bind(accountDeletionQueue).to(accountDeletionExchange).with(routingKey);
  }

  @Bean
  OutboxMessagePublisher rabbitMqOutboxMessagePublisher(
      RabbitTemplate rabbitTemplate,
      @Value("${garage.account-deletion.outbox.rabbitmq.exchange}") String exchangeName,
      @Value("${garage.account-deletion.outbox.rabbitmq.routing-key}") String routingKey) {
    return new RabbitMqOutboxMessagePublisher(rabbitTemplate, exchangeName, routingKey);
  }
}
