package com.garage.userservice.config;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import com.garage.userservice.shared.identity.AuthenticatedIdentityResolver;
import java.time.Instant;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.security.oauth2.jwt.BadJwtException;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@WebMvcTest(controllers = SecurityConfigTest.SecurityProbeController.class)
@Import({
  SecurityConfig.class,
  AuthenticatedIdentityResolver.class,
  SecurityConfigTest.SecurityProbeController.class,
  SecurityConfigTest.TestJwtDecoderConfig.class
})
class SecurityConfigTest {

  private static final String VALID_TOKEN = "valid-user-token";
  private static final String ISSUER = "https://garage.us.auth0.com/";
  private static final String SUBJECT = "auth0|alice";

  @Autowired private MockMvc mvc;

  @Test
  void rejectsApiRequestWithoutBearerToken() throws Exception {
    mvc.perform(get("/api/security-probe")).andExpect(status().isUnauthorized());
  }

  @Test
  void rejectsApiRequestWithInvalidBearerToken() throws Exception {
    mvc.perform(
            get("/api/security-probe")
                .header(HttpHeaders.AUTHORIZATION, "Bearer invalid-user-token"))
        .andExpect(status().isUnauthorized());
  }

  @Test
  void permitsHealthEndpointWithoutBearerToken() throws Exception {
    mvc.perform(get("/actuator/health/readiness")).andExpect(status().isOk());
  }

  @Test
  void extractsIdentityFromVerifiedJwtAndIgnoresClientHeaders() throws Exception {
    mvc.perform(
            get("/api/security-probe")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + VALID_TOKEN)
                .header("X-Auth0-Issuer", "https://attacker.example/")
                .header("X-Auth0-Sub", "auth0|attacker")
                .header("X-User-Id", "00000000-0000-0000-0000-000000000000"))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.issuer").value(ISSUER))
        .andExpect(jsonPath("$.subject").value(SUBJECT));
  }

  @RestController
  static class SecurityProbeController {

    private final AuthenticatedIdentityResolver identityResolver;

    SecurityProbeController(AuthenticatedIdentityResolver identityResolver) {
      this.identityResolver = identityResolver;
    }

    @GetMapping("/api/security-probe")
    AuthenticatedIdentity identity(JwtAuthenticationToken authentication) {
      return identityResolver.resolve(authentication);
    }

    @GetMapping("/actuator/health/readiness")
    String readiness() {
      return "UP";
    }
  }

  @TestConfiguration(proxyBeanMethods = false)
  static class TestJwtDecoderConfig {

    @Bean
    JwtDecoder testJwtDecoder() {
      return token -> {
        if (!VALID_TOKEN.equals(token)) {
          throw new BadJwtException("Invalid test token");
        }

        Instant issuedAt = Instant.now();
        return Jwt.withTokenValue(token)
            .header("alg", "none")
            .issuer(ISSUER)
            .subject(SUBJECT)
            .audience(List.of("garage-api"))
            .issuedAt(issuedAt)
            .expiresAt(issuedAt.plusSeconds(300))
            .build();
      };
    }
  }
}
