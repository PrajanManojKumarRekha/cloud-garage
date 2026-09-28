package com.garage.apigateway.routing;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;

import com.garage.apigateway.support.AbstractGatewayTest;
import com.github.tomakehurst.wiremock.stubbing.Scenario;
import org.junit.jupiter.api.Test;

class ProjectServiceRetryTest extends AbstractGatewayTest {

  @Test
  void transientServerErrorsOnReadsAreRetried() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects"))
            .inScenario("flaky-backend")
            .whenScenarioStateIs(Scenario.STARTED)
            .willReturn(aResponse().withStatus(500))
            .willSetStateTo("second-attempt"));
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects"))
            .inScenario("flaky-backend")
            .whenScenarioStateIs("second-attempt")
            .willReturn(aResponse().withStatus(500))
            .willSetStateTo("third-attempt"));
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects"))
            .inScenario("flaky-backend")
            .whenScenarioStateIs("third-attempt")
            .willReturn(
                aResponse()
                    .withStatus(200)
                    .withHeader("Content-Type", "application/json")
                    .withBody("{\"content\":[]}")));

    client.get().uri("/api/v1/projects").exchange().expectStatus().isOk();

    // Call count at a system boundary: how many times the gateway re-sends a request
    // is the behavior under test, not an implementation detail.
    BACKEND.verify(3, getRequestedFor(urlPathEqualTo("/api/v1/projects")));
  }

  @Test
  void writesAreNotRetried() {
    BACKEND.stubFor(
        post(urlPathEqualTo("/api/v1/projects")).willReturn(aResponse().withStatus(500)));

    client
        .post()
        .uri("/api/v1/projects")
        .header("Content-Type", "application/json")
        .bodyValue("{\"name\":\"garage\"}")
        .exchange()
        .expectStatus()
        .is5xxServerError();

    BACKEND.verify(1, postRequestedFor(urlPathEqualTo("/api/v1/projects")));
  }
}
