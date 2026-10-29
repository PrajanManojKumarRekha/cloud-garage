package com.garage.projectservice.domain.model;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class OAuthStateTest {

  private final UUID projectId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();
  private final Instant now = Instant.now();

  @Test
  void isExpiredOnlyAfterItsExpiryTime() {
    OAuthState state = new OAuthState("s", projectId, ownerId, "github", now.plusSeconds(60));

    assertThat(state.isExpired(now)).isFalse();
    assertThat(state.isExpired(now.plusSeconds(60))).isTrue();
  }

  @Test
  void matchesOnlyTheSameProjectUserAndProvider() {
    OAuthState state = new OAuthState("s", projectId, ownerId, "github", now.plusSeconds(60));

    assertThat(state.matches(projectId, ownerId, "github")).isTrue();
    assertThat(state.matches(projectId, UUID.randomUUID(), "github")).isFalse();
    assertThat(state.matches(UUID.randomUUID(), ownerId, "github")).isFalse();
    assertThat(state.matches(projectId, ownerId, "bitbucket")).isFalse();
  }
}
