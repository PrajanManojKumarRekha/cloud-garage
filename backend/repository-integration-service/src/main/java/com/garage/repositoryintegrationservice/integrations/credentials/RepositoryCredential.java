package com.garage.repositoryintegrationservice.integrations.credentials;

import java.time.Instant;
import java.util.Objects;

/** Tokens for one project's source-control connection. */
public record RepositoryCredential(
    String provider, String accessToken, String refreshToken, Instant expiresAt) {

  public RepositoryCredential {
    Objects.requireNonNull(provider, "provider");
    Objects.requireNonNull(accessToken, "accessToken");
    if (provider.isBlank() || accessToken.isBlank()) {
      throw new IllegalArgumentException("provider and accessToken must not be blank");
    }
  }

  // Records print every field by default; tokens must never reach logs.
  @Override
  public String toString() {
    return "RepositoryCredential[provider=" + provider + ", expiresAt=" + expiresAt + "]";
  }
}
