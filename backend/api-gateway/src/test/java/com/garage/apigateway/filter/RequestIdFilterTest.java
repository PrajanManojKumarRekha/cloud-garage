package com.garage.apigateway.filter;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.matching;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;

import com.garage.apigateway.support.AbstractGatewayTest;
import org.junit.jupiter.api.Test;

class RequestIdFilterTest extends AbstractGatewayTest {

  @Test
  void backendReceivesARequestId() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects")).willReturn(aResponse().withStatus(200)));

    client.get().uri("/api/v1/projects").exchange().expectStatus().isOk();

    BACKEND.verify(
        getRequestedFor(urlPathEqualTo("/api/v1/projects"))
            .withHeader("X-Request-Id", matching(".+")));
  }
}
