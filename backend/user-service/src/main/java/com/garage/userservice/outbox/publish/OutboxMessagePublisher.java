package com.garage.userservice.outbox.publish;

/** Provider-neutral boundary for publishing transactional outbox messages. */
public interface OutboxMessagePublisher {

  void publish(OutboxMessage message);
}
