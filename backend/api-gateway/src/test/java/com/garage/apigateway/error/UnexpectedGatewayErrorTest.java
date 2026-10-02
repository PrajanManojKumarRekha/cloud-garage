package com.garage.apigateway.error;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.apigateway.support.TestJwtDecoderConfig;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.web.reactive.server.WebTestClient;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

@SpringBootTest(
    webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
    properties = {"JWT_ISSUER_URI=https://issuer.example/", "JWT_AUDIENCE=garage-api"})
@Import({TestJwtDecoderConfig.class, UnexpectedGatewayErrorTest.ThrowingFilterConfig.class})
class UnexpectedGatewayErrorTest {

  @LocalServerPort private int port;

  // Unexpected gateway failures should return a safe client-facing error.
  @Test
  void unexpectedGatewayFailureReturnsSafeProblemDetails() {
    WebTestClient client =
        WebTestClient.bindToServer()
            .baseUrl("http://localhost:" + port)
            .defaultHeader(HttpHeaders.AUTHORIZATION, "Bearer " + TestJwtDecoderConfig.VALID_TOKEN)
            .build();

    client
        .get()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .is5xxServerError()
        .expectHeader()
        .contentTypeCompatibleWith(MediaType.APPLICATION_PROBLEM_JSON)
        .expectBody()
        .jsonPath("$.status")
        .isEqualTo(500)
        .jsonPath("$.title")
        .isEqualTo("Internal server error")
        .jsonPath("$.detail")
        .isEqualTo("An unexpected gateway error occurred")
        .jsonPath("$")
        .value(body -> assertThat(body.toString()).doesNotContain("simulated internal failure"));
  }

  @TestConfiguration
  static class ThrowingFilterConfig {

    @Bean
    GlobalFilter unexpectedFailureFilter() {
      return new GlobalFilter() {
        @Override
        public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
          if (exchange.getRequest().getPath().value().equals("/api/v1/projects")) {
            return Mono.error(new IllegalStateException("simulated internal failure"));
          }
          return chain.filter(exchange);
        }
      };
    }
  }
}
