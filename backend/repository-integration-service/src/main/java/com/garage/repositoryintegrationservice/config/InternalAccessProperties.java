package com.garage.repositoryintegrationservice.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * The shared secret that other Garage services must send to use /internal endpoints. Empty means
 * not configured, and /internal is then refused.
 */
@ConfigurationProperties(prefix = "garage.internal")
public record InternalAccessProperties(String secret) {

  // Records print every field by default; the secret must never reach logs.
  @Override
  public String toString() {
    return "InternalAccessProperties[secret="
        + (secret == null || secret.isBlank() ? "unset" : "set")
        + "]";
  }
}
