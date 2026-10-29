package com.garage.projectservice.integrations.oauth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import java.time.Instant;
import java.util.Map;
import org.junit.jupiter.api.Test;

class TokenResponsesTest {

  @Test
  void readsAccessRefreshAndExpiry() {
    Instant before = Instant.now();

    RepositoryCredential credential =
        TokenResponses.toCredential(
            "bitbucket",
            Map.of("access_token", "a", "refresh_token", "r", "expires_in", 7200),
            null);

    assertThat(credential.provider()).isEqualTo("bitbucket");
    assertThat(credential.accessToken()).isEqualTo("a");
    assertThat(credential.refreshToken()).isEqualTo("r");
    assertThat(credential.expiresAt()).isAfterOrEqualTo(before.plusSeconds(7200));
  }

  @Test
  void leavesExpiryEmptyWhenTokenDoesNotExpire() {
    RepositoryCredential credential =
        TokenResponses.toCredential("github", Map.of("access_token", "a"), null);

    assertThat(credential.refreshToken()).isNull();
    assertThat(credential.expiresAt()).isNull();
  }

  @Test
  void keepsPreviousRefreshTokenWhenNoneReturned() {
    RepositoryCredential credential =
        TokenResponses.toCredential("bitbucket", Map.of("access_token", "a"), "old");

    assertThat(credential.refreshToken()).isEqualTo("old");
  }

  @Test
  void rejectsResponseWithoutAccessToken() {
    assertThatThrownBy(
            () ->
                TokenResponses.toCredential(
                    "github", Map.of("error", "bad_verification_code"), null))
        .isInstanceOf(InvalidRequestException.class);
    assertThatThrownBy(() -> TokenResponses.toCredential("github", null, null))
        .isInstanceOf(InvalidRequestException.class);
  }
}
