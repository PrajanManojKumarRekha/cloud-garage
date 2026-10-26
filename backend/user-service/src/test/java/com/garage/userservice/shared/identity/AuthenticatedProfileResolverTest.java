package com.garage.userservice.shared.identity;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.userservice.shared.exceptions.ProfileClaimsRequiredException;
import java.time.Instant;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;

class AuthenticatedProfileResolverTest {

  private final AuthenticatedProfileResolver resolver = new AuthenticatedProfileResolver();

  @Test
  void resolvesVerifiedProfileFromJwtClaims() {
    var request =
        resolver.resolve(
            authentication(
                Map.of("email", " alice@example.com ", "email_verified", true, "name", " Alice ")));

    assertThat(request.email()).isEqualTo("alice@example.com");
    assertThat(request.displayName()).isEqualTo("Alice");
  }

  @Test
  void fallsBackToNicknameThenEmailLocalPart() {
    var nickname =
        resolver.resolve(
            authentication(
                Map.of("email", "alice@example.com", "email_verified", true, "nickname", "ally")));
    var emailFallback =
        resolver.resolve(
            authentication(Map.of("email", "alice@example.com", "email_verified", true)));

    assertThat(nickname.displayName()).isEqualTo("ally");
    assertThat(emailFallback.displayName()).isEqualTo("alice");
  }

  @Test
  void rejectsMissingOrUnverifiedEmail() {
    assertThatThrownBy(() -> resolver.resolve(authentication(Map.of("name", "Alice"))))
        .isInstanceOf(ProfileClaimsRequiredException.class);
    assertThatThrownBy(
            () ->
                resolver.resolve(
                    authentication(Map.of("email", "alice@example.com", "email_verified", false))))
        .isInstanceOf(ProfileClaimsRequiredException.class);
  }

  private static JwtAuthenticationToken authentication(Map<String, Object> claims) {
    Jwt.Builder jwt =
        Jwt.withTokenValue("token")
            .header("alg", "none")
            .issuedAt(Instant.now())
            .expiresAt(Instant.now().plusSeconds(60))
            .issuer("https://garage.us.auth0.com/")
            .subject("auth0|alice");
    claims.forEach(jwt::claim);
    return new JwtAuthenticationToken(jwt.build());
  }
}
