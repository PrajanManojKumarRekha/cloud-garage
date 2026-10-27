package com.garage.userservice.outbox.publish;

public enum OutboxPublishResult {
  NO_EVENT,
  PUBLISHED,
  RETRY_SCHEDULED
}
