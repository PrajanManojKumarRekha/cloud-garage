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
import jakarta.persistence.UniqueConstraint;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(
    name = "account_deletion_jobs",
    uniqueConstraints =
        @UniqueConstraint(name = "uq_account_deletion_jobs_user_id", columnNames = "user_id"))
public class AccountDeletionJob {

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

  protected AccountDeletionJob() {}

  public AccountDeletionJob(UUID userId) {
    this.userId = userId;
  }

  @PrePersist
  void onCreate() {
    if (requestedAt == null) {
      requestedAt = Instant.now();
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
}
