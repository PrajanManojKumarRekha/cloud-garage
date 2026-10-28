package com.garage.userservice.outbox.publish;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(name = "garage.account-deletion.outbox.enabled", havingValue = "true")
class OutboxPublishScheduler {

  private final OutboxPublishService publishService;

  OutboxPublishScheduler(OutboxPublishService publishService) {
    this.publishService = publishService;
  }

  @Scheduled(fixedDelayString = "${garage.account-deletion.outbox.poll-delay-ms:1000}")
  void publishNext() {
    publishService.publishNext();
  }
}
