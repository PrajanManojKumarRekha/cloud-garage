package com.garage.userservice.outbox.publish;

/** Provider-neutral boundary implemented by a future Azure Service Bus adapter. */
public interface OutboxMessagePublisher {

  void publish(OutboxMessage message);
}
