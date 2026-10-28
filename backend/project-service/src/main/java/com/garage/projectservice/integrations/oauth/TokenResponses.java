package com.garage.projectservice.integrations.oauth;

import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import java.time.Instant;
import java.util.Map;

/** Turns a provider's token response into a {@link RepositoryCredential}. */
final class TokenResponses {

  private TokenResponses() {}

  static RepositoryCredential toCredential(
      String provider, Map<String, Object> body, String fallbackRefreshToken) {
    Object access = body == null ? null : body.get("access_token");
    if (!(access instanceof String token) || token.isBlank()) {
      throw new InvalidRequestException("The provider did not grant access");
    }
    String refreshToken =
        body.get("refresh_token") instanceof String refresh && !refresh.isBlank()
            ? refresh
            : fallbackRefreshToken;
    Instant expiresAt =
        body.get("expires_in") instanceof Number seconds
            ? Instant.now().plusSeconds(seconds.longValue())
            : null;
    return new RepositoryCredential(provider, token, refreshToken, expiresAt);
  }
}
