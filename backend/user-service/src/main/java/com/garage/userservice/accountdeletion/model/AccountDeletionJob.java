package com.garage.userservice.accountdeletion.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.Objects;
import java.util.UUID;
import java.util.regex.Pattern;

@Entity
@Table(name = "account_deletion_jobs")
public class AccountDeletionJob {

  private static final Pattern FAILURE_CODE_PATTERN = Pattern.compile("[A-Z0-9_]+");

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  @Column(nullable = false, updatable = false)
  private UUID id;

  @Column(name = "user_id", nullable = false, updatable = false)
  private UUID userId;

  @Enumerated(EnumType.STRING)
  @Column(nullable = false, length = 20)
  private AccountDeletionJobStatus status = AccountDeletionJobStatus.PENDING;

  @Column(name = "requested_at", nullable = false, updatable = false)
  private Instant requestedAt;

  @Column(name = "updated_at", nullable = false)
  private Instant updatedAt;

  @Column(name = "processing_started_at")
  private Instant processingStartedAt;

  @Column(name = "completed_at")
  private Instant completedAt;

  @Column(name = "failed_at")
  private Instant failedAt;

  @Column(name = "failure_code", length = 100)
  private String failureCode;

  protected AccountDeletionJob() {}

  public AccountDeletionJob(UUID userId) {
    this.userId = userId;
  }

  @PrePersist
  void onCreate() {
    if (requestedAt == null) {
      requestedAt = Instant.now();
    }
    if (updatedAt == null) {
      updatedAt = requestedAt;
    }
  }

  public UUID getId() {
    return id;
  }

  public UUID getUserId() {
    return userId;
  }

  public AccountDeletionJobStatus getStatus() {
    return status;
  }

  public Instant getRequestedAt() {
    return requestedAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }

  public Instant getProcessingStartedAt() {
    return processingStartedAt;
  }

  public Instant getCompletedAt() {
    return completedAt;
  }

  public Instant getFailedAt() {
    return failedAt;
  }

  public String getFailureCode() {
    return failureCode;
  }

  public void markProcessing(Instant occurredAt) {
    Instant timestamp = Objects.requireNonNull(occurredAt, "occurredAt");
    status = AccountDeletionJobStatus.PROCESSING;
    processingStartedAt = timestamp;
    completedAt = null;
    failedAt = null;
    failureCode = null;
    updatedAt = timestamp;
  }

  public void markCompleted(Instant occurredAt) {
    Instant timestamp = Objects.requireNonNull(occurredAt, "occurredAt");
    status = AccountDeletionJobStatus.COMPLETED;
    completedAt = timestamp;
    failedAt = null;
    failureCode = null;
    updatedAt = timestamp;
  }

  public void markFailed(String sanitizedFailureCode, Instant occurredAt) {
    if (sanitizedFailureCode == null
        || sanitizedFailureCode.length() > 100
        || !FAILURE_CODE_PATTERN.matcher(sanitizedFailureCode).matches()) {
      throw new IllegalArgumentException(
          "failure code must contain only uppercase letters, digits, and underscores");
    }
    Instant timestamp = Objects.requireNonNull(occurredAt, "occurredAt");
    status = AccountDeletionJobStatus.FAILED;
    completedAt = null;
    failedAt = timestamp;
    failureCode = sanitizedFailureCode;
    updatedAt = timestamp;
  }
}
