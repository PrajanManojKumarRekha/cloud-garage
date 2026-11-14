package com.garage.repositoryintegrationservice.domain.model;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class OAuthStateTest {

  private static final UUID PROJECT = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID OWNER = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final Instant EXPIRES_AT = Instant.parse("2026-11-13T12:00:00Z");

  private final OAuthState state =
      new OAuthState("state-1", PROJECT, OWNER, SourceControlProvider.GITHUB, EXPIRES_AT);

  @Test
  void isNotExpiredBeforeExpiry() {
    assertThat(state.isExpired(EXPIRES_AT.minusSeconds(1))).isFalse();
  }

  @Test
  void isExpiredFromTheExpiryInstant() {
    assertThat(state.isExpired(EXPIRES_AT)).isTrue();
  }

  @Test
  void matchesOnlyTheProjectOwnerAndProviderThatStartedIt() {
    assertThat(state.matches(PROJECT, OWNER, SourceControlProvider.GITHUB)).isTrue();
    assertThat(state.matches(PROJECT, OWNER, SourceControlProvider.BITBUCKET)).isFalse();
    assertThat(state.matches(UUID.randomUUID(), OWNER, SourceControlProvider.GITHUB)).isFalse();
    assertThat(state.matches(PROJECT, UUID.randomUUID(), SourceControlProvider.GITHUB)).isFalse();
  }
}
