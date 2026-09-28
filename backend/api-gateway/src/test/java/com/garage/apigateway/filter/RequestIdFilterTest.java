package com.garage.apigateway.filter;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.matching;
import static com.github.tomakehurst.wiremock.client.WireMock.notMatching;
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

  @Test
  void responseCarriesTheSameRequestIdSentToTheBackend() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects")).willReturn(aResponse().withStatus(200)));

    String returnedId =
        client
            .get()
            .uri("/api/v1/projects")
            .exchange()
            .expectStatus()
            .isOk()
            .expectHeader()
            .exists("X-Request-Id")
            .returnResult(Void.class)
            .getResponseHeaders()
            .getFirst("X-Request-Id");

    BACKEND.verify(
        getRequestedFor(urlPathEqualTo("/api/v1/projects"))
            .withHeader("X-Request-Id", equalTo(returnedId)));
  }

  @Test
  void clientSuppliedRequestIdIsNotTrusted() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects")).willReturn(aResponse().withStatus(200)));

    client
        .get()
        .uri("/api/v1/projects")
        .header("X-Request-Id", "spoofed-by-client")
        .exchange()
        .expectStatus()
        .isOk();

    BACKEND.verify(
        getRequestedFor(urlPathEqualTo("/api/v1/projects"))
            .withHeader("X-Request-Id", notMatching("spoofed-by-client")));
  }
}
