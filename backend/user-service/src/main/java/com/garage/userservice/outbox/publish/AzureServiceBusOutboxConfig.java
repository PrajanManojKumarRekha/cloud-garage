package com.garage.userservice.outbox.publish;

import com.azure.identity.DefaultAzureCredentialBuilder;
import com.azure.messaging.servicebus.ServiceBusClientBuilder;
import com.azure.messaging.servicebus.ServiceBusSenderClient;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableScheduling;

@Configuration(proxyBeanMethods = false)
@EnableScheduling
@ConditionalOnProperty(name = "garage.account-deletion.outbox.enabled", havingValue = "true")
@ConditionalOnProperty(
    name = "garage.account-deletion.outbox.provider",
    havingValue = "azure",
    matchIfMissing = true)
class AzureServiceBusOutboxConfig {

  @Bean(destroyMethod = "close")
  ServiceBusSenderClient accountDeletionServiceBusSender(
      @Value("${garage.account-deletion.outbox.azure.fully-qualified-namespace}") String namespace,
      @Value("${garage.account-deletion.outbox.azure.queue-name}") String queueName) {
    if (namespace.isBlank()) {
      throw new IllegalStateException(
          "garage.account-deletion.outbox.azure.fully-qualified-namespace is required when Azure "
              + "outbox publishing is enabled");
    }
    if (queueName.isBlank()) {
      throw new IllegalStateException(
          "garage.account-deletion.outbox.azure.queue-name is required when Azure outbox publishing is enabled");
    }

    return new ServiceBusClientBuilder()
        .credential(namespace, new DefaultAzureCredentialBuilder().build())
        .sender()
        .queueName(queueName)
        .buildClient();
  }

  @Bean
  OutboxMessagePublisher azureServiceBusOutboxMessagePublisher(
      ServiceBusSenderClient accountDeletionServiceBusSender) {
    return new AzureServiceBusOutboxMessagePublisher(accountDeletionServiceBusSender);
  }
}
