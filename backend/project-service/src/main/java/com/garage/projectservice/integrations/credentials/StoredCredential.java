package com.garage.projectservice.integrations.credentials;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;

/**
 * JPA entity mapping to repository_credentials table.
 *
 * <p>Represents one encrypted OAuth credential stored in PostgreSQL. Fields contain encrypted
 * tokens; decryption happens only in memory when needed (see next commit: CredentialEncryption and
 * DatabaseCredentialStore).
 *
 * <p>IMPORTANT: toString() never exposes encrypted tokens. Logs should only show integration ID and
 * timestamp, never credential data.
 */
@Entity
@Table(name = "repository_credentials")
public class StoredCredential {

  @Id private UUID integrationId;

  @Column(name = "access_token_encrypted", nullable = false)
  private String accessTokenEncrypted;

  @Column(name = "refresh_token_encrypted")
  private String refreshTokenEncrypted;

  @Column(name = "expires_at")
  private Instant expiresAt;

  @Column(name = "created_at", nullable = false)
  private Instant createdAt;

  @Column(name = "updated_at", nullable = false)
  private Instant updatedAt;

  // Constructors

  /** No-arg constructor for JPA. */
  public StoredCredential() {}

  /** Constructor for creating new credentials. */
  public StoredCredential(
      UUID integrationId,
      String accessTokenEncrypted,
      String refreshTokenEncrypted,
      Instant expiresAt) {
    this.integrationId = integrationId;
    this.accessTokenEncrypted = accessTokenEncrypted;
    this.refreshTokenEncrypted = refreshTokenEncrypted;
    this.expiresAt = expiresAt;
    this.createdAt = Instant.now();
    this.updatedAt = Instant.now();
  }

  // Getters

  public UUID getIntegrationId() {
    return integrationId;
  }

  public String getAccessTokenEncrypted() {
    return accessTokenEncrypted;
  }

  public String getRefreshTokenEncrypted() {
    return refreshTokenEncrypted;
  }

  public Instant getExpiresAt() {
    return expiresAt;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }

  // Setters (update updatedAt on every change)

  public void setAccessTokenEncrypted(String accessTokenEncrypted) {
    this.accessTokenEncrypted = accessTokenEncrypted;
    this.updatedAt = Instant.now();
  }

  public void setRefreshTokenEncrypted(String refreshTokenEncrypted) {
    this.refreshTokenEncrypted = refreshTokenEncrypted;
    this.updatedAt = Instant.now();
  }

  public void setExpiresAt(Instant expiresAt) {
    this.expiresAt = expiresAt;
    this.updatedAt = Instant.now();
  }

  /**
   * Safe toString: never exposes encrypted tokens. Logs should show only non-sensitive metadata.
   */
  @Override
  public String toString() {
    return "StoredCredential[integrationId="
        + integrationId
        + ", expiresAt="
        + expiresAt
        + ", createdAt="
        + createdAt
        + "]";
  }
}
