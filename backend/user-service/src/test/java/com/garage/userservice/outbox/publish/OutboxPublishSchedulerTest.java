package com.garage.userservice.outbox.publish;

import static org.mockito.Mockito.verify;

import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

class OutboxPublishSchedulerTest {

  @Test
  void delegatesOnePublishAttemptPerTick() {
    OutboxPublishService publishService = Mockito.mock(OutboxPublishService.class);
    OutboxPublishScheduler scheduler = new OutboxPublishScheduler(publishService);

    scheduler.publishNext();

    verify(publishService).publishNext();
  }
}
