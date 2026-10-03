package com.garage.apigateway.error;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.apigateway.support.TestJwtDecoderConfig;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;

@ExtendWith(OutputCaptureExtension.class)
@SpringBootTest(
    webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
    properties = {"JWT_ISSUER_URI=https://issuer.example/", "JWT_AUDIENCE=garage-api"})
@Import(TestJwtDecoderConfig.class)
class UpstreamUnavailableTest {

  @DynamicPropertySource
  static void unreachableUpstream(DynamicPropertyRegistry registry) {
    registry.add("PROJECT_SERVICE_URI", () -> "http://127.0.0.1:1");
  }

  @LocalServerPort private int port;

  private WebTestClient client;

  @BeforeEach
  void setUp() {
    client =
        WebTestClient.bindToServer()
            .baseUrl("http://localhost:" + port)
            .defaultHeader(HttpHeaders.AUTHORIZATION, "Bearer " + TestJwtDecoderConfig.VALID_TOKEN)
            .build();
  }

  // Upstream failures should be traceable to the request that encountered them.
  @Test
  void upstreamFailureIsLoggedWithRequestId(CapturedOutput output) {
    String requestId =
        client
            .get()
            .uri("/api/v1/projects")
            .exchange()
            .expectStatus()
            .isEqualTo(HttpStatus.SERVICE_UNAVAILABLE)
            .expectHeader()
            .exists("X-Request-Id")
            .returnResult(Void.class)
            .getResponseHeaders()
            .getFirst("X-Request-Id");

    assertThat(requestId).isNotBlank();
    assertThat(output.getOut()).contains("requestId=" + requestId);
    assertThat(output.getOut()).contains("upstream");
  }

  @Test
  void unreachableUpstreamIsReportedAsServiceUnavailable() {
    client
        .get()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .isEqualTo(HttpStatus.SERVICE_UNAVAILABLE)
        .expectHeader()
        .contentTypeCompatibleWith(MediaType.APPLICATION_PROBLEM_JSON)
        .expectBody()
        .jsonPath("$.title")
        .isEqualTo("Service unavailable")
        .jsonPath("$.detail")
        .isEqualTo("The upstream service is temporarily unavailable");
  }
}
