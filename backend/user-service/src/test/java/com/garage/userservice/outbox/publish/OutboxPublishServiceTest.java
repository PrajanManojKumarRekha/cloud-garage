package com.garage.userservice.outbox.publish;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;

import com.garage.userservice.outbox.model.OutboxEvent;
import com.garage.userservice.outbox.repository.OutboxEventRepository;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class OutboxPublishServiceTest {

  private static final UUID JOB_ID = UUID.fromString("87fa9df5-1d54-46c9-b403-24ad50591b42");
  private static final String EVENT_TYPE = "garage.account.deletion.requested.v1";
  private static final String PAYLOAD = "{\"schemaVersion\":1}";

  @Mock private OutboxEventRepository repository;
  @Mock private OutboxMessagePublisher publisher;

  @InjectMocks private OutboxPublishService service;

  @Test
  void publishesReadyEventAndMarksItAcknowledged() {
    OutboxEvent event = event();
    given(repository.findNextReadyForPublishing(any(Instant.class))).willReturn(Optional.of(event));

    OutboxPublishResult result = service.publishNext();

    assertThat(result).isEqualTo(OutboxPublishResult.PUBLISHED);
    ArgumentCaptor<OutboxMessage> messageCaptor = ArgumentCaptor.forClass(OutboxMessage.class);
    verify(publisher).publish(messageCaptor.capture());
    assertThat(messageCaptor.getValue().messageId()).isEqualTo(JOB_ID);
    assertThat(messageCaptor.getValue().eventType()).isEqualTo(EVENT_TYPE);
    assertThat(messageCaptor.getValue().payload()).isEqualTo(PAYLOAD);
    assertThat(event.getPublishAttempts()).isEqualTo(1);
    assertThat(event.getPublishedAt()).isNotNull();
    assertThat(event.getNextAttemptAt()).isNull();
    assertThat(event.getLastError()).isNull();
  }

  @Test
  void schedulesRetryWithoutPublishingWhenProviderFails() {
    OutboxEvent event = event();
    given(repository.findNextReadyForPublishing(any(Instant.class))).willReturn(Optional.of(event));
    willThrow(new IllegalStateException("provider details must not be persisted"))
        .given(publisher)
        .publish(any());

    Instant beforeAttempt = Instant.now();
    OutboxPublishResult result = service.publishNext();

    assertThat(result).isEqualTo(OutboxPublishResult.RETRY_SCHEDULED);
    assertThat(event.getPublishAttempts()).isEqualTo(1);
    assertThat(event.getPublishedAt()).isNull();
    assertThat(event.getNextAttemptAt()).isAfter(beforeAttempt);
    assertThat(event.getLastError()).isEqualTo("IllegalStateException");
  }

  @Test
  void reportsNoWorkWithoutCallingProvider() {
    given(repository.findNextReadyForPublishing(any(Instant.class))).willReturn(Optional.empty());

    assertThat(service.publishNext()).isEqualTo(OutboxPublishResult.NO_EVENT);

    verifyNoInteractions(publisher);
  }

  private static OutboxEvent event() {
    return new OutboxEvent("ACCOUNT_DELETION", JOB_ID, EVENT_TYPE, PAYLOAD);
  }
}
