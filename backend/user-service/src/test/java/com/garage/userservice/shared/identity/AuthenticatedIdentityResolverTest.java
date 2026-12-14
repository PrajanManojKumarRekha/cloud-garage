package com.garage.userservice.shared.identity;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.Instant;
import org.junit.jupiter.api.Test;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;

class AuthenticatedIdentityResolverTest {

  private final AuthenticatedIdentityResolver resolver = new AuthenticatedIdentityResolver();

  @Test
  void resolvesIssuerAndSubjectFromAuthenticatedJwt() {
    Jwt jwt = jwt("https://garage.us.auth0.com/", "auth0|alice");

    AuthenticatedIdentity identity = resolver.resolve(new JwtAuthenticationToken(jwt));

    assertThat(identity.issuer()).isEqualTo("https://garage.us.auth0.com/");
    assertThat(identity.subject()).isEqualTo("auth0|alice");
  }

  @Test
  void rejectsJwtWithoutSubject() {
    Jwt jwt = jwt("https://garage.us.auth0.com/", null);

    assertThatThrownBy(() -> resolver.resolve(new JwtAuthenticationToken(jwt)))
        .isInstanceOf(BadCredentialsException.class)
        .hasMessage("Authenticated JWT must contain issuer and subject claims");
  }

  private static Jwt jwt(String issuer, String subject) {
    Instant issuedAt = Instant.now();
    Jwt.Builder builder =
        Jwt.withTokenValue("token")
            .header("alg", "none")
            .issuer(issuer)
            .issuedAt(issuedAt)
            .expiresAt(issuedAt.plusSeconds(300));
    if (subject != null) {
      builder.subject(subject);
    }
    return builder.build();
  }
}
