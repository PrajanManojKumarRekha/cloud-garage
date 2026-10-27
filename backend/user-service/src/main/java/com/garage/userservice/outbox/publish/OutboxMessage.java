package com.garage.userservice.outbox.publish;

import java.util.UUID;

public record OutboxMessage(UUID messageId, String eventType, String payload) {}
