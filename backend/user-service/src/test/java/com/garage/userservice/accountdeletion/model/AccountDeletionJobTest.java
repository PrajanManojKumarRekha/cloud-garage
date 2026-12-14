package com.garage.userservice.accountdeletion.model;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class AccountDeletionJobTest {

  private static final Instant OCCURRED_AT = Instant.parse("2026-10-27T17:00:00Z");

  @Test
  void recordsProcessingAndCompletionTimestamps() {
    AccountDeletionJob job = new AccountDeletionJob(UUID.randomUUID());

    job.markProcessing(OCCURRED_AT);
    job.markCompleted(OCCURRED_AT.plusSeconds(5));

    assertThat(job.getStatus()).isEqualTo(AccountDeletionJobStatus.COMPLETED);
    assertThat(job.getProcessingStartedAt()).isEqualTo(OCCURRED_AT);
    assertThat(job.getCompletedAt()).isEqualTo(OCCURRED_AT.plusSeconds(5));
    assertThat(job.getUpdatedAt()).isEqualTo(OCCURRED_AT.plusSeconds(5));
    assertThat(job.getFailedAt()).isNull();
    assertThat(job.getFailureCode()).isNull();
  }

  @Test
  void recordsOnlySanitizedFailureCodes() {
    AccountDeletionJob job = new AccountDeletionJob(UUID.randomUUID());

    job.markFailed("PROJECT_CLEANUP_FAILED", OCCURRED_AT);

    assertThat(job.getStatus()).isEqualTo(AccountDeletionJobStatus.FAILED);
    assertThat(job.getFailedAt()).isEqualTo(OCCURRED_AT);
    assertThat(job.getFailureCode()).isEqualTo("PROJECT_CLEANUP_FAILED");
    assertThatThrownBy(() -> job.markFailed("request failed: secret detail", OCCURRED_AT))
        .isInstanceOf(IllegalArgumentException.class);
  }
}
