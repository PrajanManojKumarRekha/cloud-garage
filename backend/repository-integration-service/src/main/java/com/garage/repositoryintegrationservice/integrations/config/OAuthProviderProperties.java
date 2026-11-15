package com.garage.repositoryintegrationservice.integrations.config;

import java.util.Map;
import org.springframework.boot.context.properties.ConfigurationProperties;

/** OAuth client settings for each source-control provider, keyed by provider name. */
@ConfigurationProperties(prefix = "garage")
public record OAuthProviderProperties(Map<String, ProviderSettings> integrations) {

  public record ProviderSettings(
      String clientId, String clientSecret, String redirectUri, String scopes) {

    // Records print every field by default; the secret must never reach logs.
    @Override
    public String toString() {
      return "ProviderSettings[clientId=" + clientId + ", redirectUri=" + redirectUri + "]";
    }
  }
}
