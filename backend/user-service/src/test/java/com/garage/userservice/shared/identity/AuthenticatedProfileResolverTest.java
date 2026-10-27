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

  private static final String NAMESPACED_EMAIL =
      "https://garage-project-service/claims/email";
  private static final String NAMESPACED_EMAIL_VERIFIED =
      "https://garage-project-service/claims/email_verified";
  private static final String NAMESPACED_DISPLAY_NAME =
      "https://garage-project-service/claims/display_name";

  private final AuthenticatedProfileResolver resolver = new AuthenticatedProfileResolver();

  @Test
  void prefersNamespacedProfileClaims() {
    var request =
        resolver.resolve(
            authentication(
                Map.of(
                    NAMESPACED_EMAIL,
                    " namespaced@example.com ",
                    NAMESPACED_EMAIL_VERIFIED,
                    true,
                    NAMESPACED_DISPLAY_NAME,
                    " Namespaced Alice ",
                    "email",
                    "standard@example.com",
                    "email_verified",
                    true,
                    "name",
                    "Standard Alice")));

    assertThat(request.email()).isEqualTo("namespaced@example.com");
    assertThat(request.displayName()).isEqualTo("Namespaced Alice");
  }

  @Test
  void fallsBackToStandardAuth0ClaimsWhenNamespacedPairIsAbsent() {
    var request =
        resolver.resolve(
            authentication(
                Map.of("email", " alice@example.com ", "email_verified", true, "name", " Alice ")));

    assertThat(request.email()).isEqualTo("alice@example.com");
    assertThat(request.displayName()).isEqualTo("Alice");
  }

  @Test
  void fallsBackToStandardNameThenNicknameThenEmailLocalPart() {
    var standardName =
        resolver.resolve(
            authentication(
                Map.of(
                    NAMESPACED_EMAIL,
                    "alice@example.com",
                    NAMESPACED_EMAIL_VERIFIED,
                    true,
                    "name",
                    "Alice")));
    var nickname =
        resolver.resolve(
            authentication(
                Map.of("email", "alice@example.com", "email_verified", true, "nickname", "ally")));
    var emailFallback =
        resolver.resolve(
            authentication(Map.of("email", "alice@example.com", "email_verified", true)));

    assertThat(standardName.displayName()).isEqualTo("Alice");
    assertThat(nickname.displayName()).isEqualTo("ally");
    assertThat(emailFallback.displayName()).isEqualTo("alice");
  }

  @Test
  void rejectsMissingEmailPair() {
    assertThatThrownBy(() -> resolver.resolve(authentication(Map.of("name", "Alice"))))
        .isInstanceOf(ProfileClaimsRequiredException.class);
  }

  @Test
  void rejectsPartialNamespacedPairWithoutMixingStandardClaims() {
    assertThatThrownBy(
            () ->
                resolver.resolve(
                    authentication(
                        Map.of(
                            NAMESPACED_EMAIL,
                            "alice@example.com",
                            "email_verified",
                            true))))
        .isInstanceOf(ProfileClaimsRequiredException.class);
    assertThatThrownBy(
            () ->
                resolver.resolve(
                    authentication(
                        Map.of(
                            NAMESPACED_EMAIL_VERIFIED,
                            true,
                            "email",
                            "alice@example.com"))))
        .isInstanceOf(ProfileClaimsRequiredException.class);
  }

  @Test
  void rejectsMalformedEmailAndNonBooleanVerificationFlag() {
    assertThatThrownBy(
            () ->
                resolver.resolve(
                    authentication(Map.of("email", "not-an-email", "email_verified", true))))
        .isInstanceOf(ProfileClaimsRequiredException.class);
    assertThatThrownBy(
            () ->
                resolver.resolve(
                    authentication(
                        Map.of("email", "alice@example.com", "email_verified", "true"))))
        .isInstanceOf(ProfileClaimsRequiredException.class);
  }

  @Test
  void rejectsUnverifiedEmail() {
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
