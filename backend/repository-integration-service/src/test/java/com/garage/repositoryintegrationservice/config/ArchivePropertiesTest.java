package com.garage.repositoryintegrationservice.config;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import org.junit.jupiter.api.Test;

class ArchivePropertiesTest {

  @Test
  void usesTheGivenLimits() {
    ArchiveProperties properties = new ArchiveProperties(1024L, Duration.ofSeconds(5));

    assertThat(properties.maxBytes()).isEqualTo(1024L);
    assertThat(properties.timeout()).isEqualTo(Duration.ofSeconds(5));
  }

  @Test
  void fallsBackToTheDefaultsWhenNothingUsableIsGiven() {
    assertThat(new ArchiveProperties(null, null).maxBytes())
        .isEqualTo(ArchiveProperties.DEFAULT_MAX_BYTES);
    assertThat(new ArchiveProperties(0L, Duration.ZERO).maxBytes())
        .isEqualTo(ArchiveProperties.DEFAULT_MAX_BYTES);
    assertThat(new ArchiveProperties(-1L, Duration.ofSeconds(-1)).timeout())
        .isEqualTo(ArchiveProperties.DEFAULT_TIMEOUT);
  }

  @Test
  void defaultsToFiftyMebibytesAndSixtySeconds() {
    assertThat(ArchiveProperties.DEFAULT_MAX_BYTES).isEqualTo(50L * 1024 * 1024);
    assertThat(ArchiveProperties.DEFAULT_TIMEOUT).isEqualTo(Duration.ofSeconds(60));
  }
}
