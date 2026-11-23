package com.garage.repositoryintegrationservice.config;

import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * What one repository archive download may spend: its size in bytes and the time for the whole
 * download. A missing or non-positive value falls back to the default.
 */
@ConfigurationProperties(prefix = "garage.archive")
public record ArchiveProperties(Long maxBytes, Duration timeout) {

  public static final long DEFAULT_MAX_BYTES = 50L * 1024 * 1024;
  public static final Duration DEFAULT_TIMEOUT = Duration.ofSeconds(60);

  public ArchiveProperties {
    if (maxBytes == null || maxBytes <= 0) {
      maxBytes = DEFAULT_MAX_BYTES;
    }
    if (timeout == null || timeout.isZero() || timeout.isNegative()) {
      timeout = DEFAULT_TIMEOUT;
    }
  }
}
