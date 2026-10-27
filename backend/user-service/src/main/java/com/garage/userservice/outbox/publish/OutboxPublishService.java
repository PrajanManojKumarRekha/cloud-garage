package com.garage.userservice.outbox.publish;

import com.garage.userservice.outbox.model.OutboxEvent;
import com.garage.userservice.outbox.repository.OutboxEventRepository;
import java.time.Duration;
import java.time.Instant;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@ConditionalOnProperty(name = "garage.account-deletion.outbox.enabled", havingValue = "true")
public class OutboxPublishService {

  private static final Duration MAX_RETRY_DELAY = Duration.ofMinutes(5);

  private final OutboxEventRepository repository;
  private final OutboxMessagePublisher publisher;

  public OutboxPublishService(OutboxEventRepository repository, OutboxMessagePublisher publisher) {
    this.repository = repository;
    this.publisher = publisher;
  }

  @Transactional
  public OutboxPublishResult publishNext() {
    Instant attemptedAt = Instant.now();
    return repository
        .findNextReadyForPublishing(attemptedAt)
        .map(event -> publish(event, attemptedAt))
        .orElse(OutboxPublishResult.NO_EVENT);
  }

  private OutboxPublishResult publish(OutboxEvent event, Instant attemptedAt) {
    event.recordAttempt();
    try {
      publisher.publish(
          new OutboxMessage(event.getAggregateId(), event.getEventType(), event.getPayload()));
      event.recordPublished(attemptedAt);
      return OutboxPublishResult.PUBLISHED;
    } catch (RuntimeException exception) {
      event.recordFailure(
          exception.getClass().getSimpleName(),
          attemptedAt.plus(retryDelay(event.getPublishAttempts())));
      return OutboxPublishResult.RETRY_SCHEDULED;
    }
  }

  private static Duration retryDelay(int attempt) {
    int exponent = Math.min(Math.max(attempt - 1, 0), 8);
    Duration delay = Duration.ofSeconds(1L << exponent);
    return delay.compareTo(MAX_RETRY_DELAY) > 0 ? MAX_RETRY_DELAY : delay;
  }
}
