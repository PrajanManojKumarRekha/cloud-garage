package com.garage.projectservice.domain.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;

/** One-time value that ties an OAuth callback back to the user and project that started it. */
@Entity
@Table(name = "oauth_states")
public class OAuthState {

  @Id private String state;

  @Column(nullable = false)
  private UUID projectId;

  @Column(nullable = false)
  private UUID ownerUserId;

  @Column(nullable = false)
  private String provider;

  @Column(nullable = false)
  private Instant expiresAt;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  protected OAuthState() {}

  public OAuthState(
      String state, UUID projectId, UUID ownerUserId, String provider, Instant expiresAt) {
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

  public boolean matches(UUID projectId, UUID ownerUserId, String provider) {
    return this.projectId.equals(projectId)
        && this.ownerUserId.equals(ownerUserId)
        && this.provider.equals(provider);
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

  public String getProvider() {
    return provider;
  }

  public Instant getExpiresAt() {
    return expiresAt;
  }
}
