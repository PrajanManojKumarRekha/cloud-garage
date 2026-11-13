package com.garage.repositoryintegrationservice.domain.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;

/** One-time value that ties an OAuth callback back to the user and project that started it. */
@Entity
@Table(name = "oauth_states")
public class OAuthState {

  @Id private String state;

  @Column(nullable = false, updatable = false)
  private UUID projectId;

  @Column(nullable = false, updatable = false)
  private UUID ownerUserId;

  @Enumerated(EnumType.STRING)
  @Column(nullable = false, updatable = false)
  private SourceControlProvider provider;

  @Column(nullable = false, updatable = false)
  private Instant expiresAt;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  protected OAuthState() {}

  public OAuthState(
      String state,
      UUID projectId,
      UUID ownerUserId,
      SourceControlProvider provider,
      Instant expiresAt) {
    this.state = state;
    this.projectId = projectId;
    this.ownerUserId = ownerUserId;
    this.provider = provider;
    this.expiresAt = expiresAt;
    this.createdAt = Instant.now();
  }

  public boolean isExpired(Instant now) {
    return !expiresAt.isAfter(now);
  }

  public boolean matches(UUID projectId, UUID ownerUserId, SourceControlProvider provider) {
    return this.projectId.equals(projectId)
        && this.ownerUserId.equals(ownerUserId)
        && this.provider == provider;
  }

  public String getState() {
    return state;
  }

  public UUID getProjectId() {
    return projectId;
  }

  public UUID getOwnerUserId() {
    return ownerUserId;
  }

  public SourceControlProvider getProvider() {
    return provider;
  }

  public Instant getExpiresAt() {
    return expiresAt;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }
}
