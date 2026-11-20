package com.garage.apigateway.config;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;
import static org.assertj.core.api.Assertions.assertThat;

import com.garage.apigateway.support.AbstractGatewayTest;
import org.junit.jupiter.api.Test;
import org.springframework.test.context.TestPropertySource;

@TestPropertySource(properties = "garage.management.expose-metrics=true")
class ActuatorExposureSecurityTest extends AbstractGatewayTest {

  @Test
  void prometheusEndpointIsPublicWhenExposeMetricsEnabled() {
    client.get().uri("/actuator/prometheus").exchange().expectStatus().isOk();
  }

  @Test
  void prometheusExportsIdentityResolutionTimerAfterProjectRoute() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects")).willReturn(aResponse().withStatus(200)));

    client.get().uri("/api/v1/projects").exchange().expectStatus().isOk();

    client
        .get()
        .uri("/actuator/prometheus")
        .exchange()
        .expectStatus()
        .isOk()
        .expectBody(String.class)
        .value(
            body -> {
              assertThat(body).contains("garage_gateway_identity_resolution_seconds");
              assertThat(body).contains("garage_gateway_project_proxy_seconds");
            });
  }
}
