package com.garage.apigateway.config;

import com.garage.apigateway.support.TestJwtDecoderConfig;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(
    webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
    properties = {
      "spring.profiles.active=default",
      "garage.management.expose-metrics=false",
      "JWT_ISSUER_URI=https://issuer.example/",
      "JWT_AUDIENCE=garage-api"
    })
@Import(TestJwtDecoderConfig.class)
class SecurityConfigTest {

  @LocalServerPort private int port;

  private WebTestClient client;

  @BeforeEach
  void setUp() {
    client = WebTestClient.bindToServer().baseUrl("http://localhost:" + port).build();
  }

  @Test
  void apiRequestWithoutTokenIsUnauthorized() {
    client.get().uri("/api/v1/projects").exchange().expectStatus().isUnauthorized();
  }

  @Test
  void userRegistrationWithoutTokenIsUnauthorized() {
    client.post().uri("/api/v1/users").exchange().expectStatus().isUnauthorized();
  }

  @Test
  void currentUserRequestWithoutTokenIsUnauthorized() {
    client.get().uri("/api/v1/users/me").exchange().expectStatus().isUnauthorized();
    client.put().uri("/api/v1/users/me").exchange().expectStatus().isUnauthorized();
  }

  @Test
  void healthEndpointIsPublic() {
    client.get().uri("/actuator/health/liveness").exchange().expectStatus().isOk();
  }

  @Test
  void prometheusEndpointIsDeniedByDefault() {
    client.get().uri("/actuator/prometheus").exchange().expectStatus().isUnauthorized();
  }
}
