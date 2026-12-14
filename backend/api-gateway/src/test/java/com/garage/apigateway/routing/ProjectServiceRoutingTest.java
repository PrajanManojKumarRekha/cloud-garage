package com.garage.apigateway.routing;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.anyRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.anyUrl;
import static com.github.tomakehurst.wiremock.client.WireMock.containing;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.equalToJson;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;

import com.garage.apigateway.support.AbstractGatewayTest;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;

class ProjectServiceRoutingTest extends AbstractGatewayTest {

  @Test
  void listRequestReachesBackend() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects"))
            .willReturn(
                aResponse()
                    .withStatus(200)
                    .withHeader("Content-Type", "application/json")
                    .withBody("{\"content\":[]}")));

    client
        .get()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .isOk()
        .expectBody()
        .jsonPath("$.content")
        .isArray();
  }

  @Test
  void singleProjectPathIsForwardedUnchanged() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects/abc-123"))
            .willReturn(
                aResponse()
                    .withStatus(200)
                    .withHeader("Content-Type", "application/json")
                    .withBody("{\"id\":\"abc-123\"}")));

    client
        .get()
        .uri("/api/v1/projects/abc-123")
        .exchange()
        .expectStatus()
        .isOk()
        .expectBody()
        .jsonPath("$.id")
        .isEqualTo("abc-123");
  }

  @Test
  void createRequestForwardsBodyAndContentType() {
    BACKEND.stubFor(
        post(urlPathEqualTo("/api/v1/projects"))
            .willReturn(
                aResponse()
                    .withStatus(201)
                    .withHeader("Content-Type", "application/json")
                    .withBody("{\"id\":\"new-1\"}")));

    client
        .post()
        .uri("/api/v1/projects")
        .contentType(MediaType.APPLICATION_JSON)
        .bodyValue("{\"name\":\"garage\"}")
        .exchange()
        .expectStatus()
        .isCreated();

    BACKEND.verify(
        postRequestedFor(urlPathEqualTo("/api/v1/projects"))
            .withHeader("Content-Type", containing("application/json"))
            .withRequestBody(equalToJson("{\"name\":\"garage\"}")));
  }

  @Test
  void paginationQueryParametersAreForwarded() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects"))
            .withQueryParam("page", equalTo("0"))
            .withQueryParam("size", equalTo("20"))
            .willReturn(
                aResponse()
                    .withStatus(200)
                    .withHeader("Content-Type", "application/json")
                    .withBody("{\"content\":[]}")));

    client.get().uri("/api/v1/projects?page=0&size=20").exchange().expectStatus().isOk();
  }

  // Backend problem responses should pass through without gateway rewriting.
  @Test
  void backendProblemDetailsArePassedThroughUnchanged() {
    String problemBody =
        """
        {
          "type": "about:blank",
          "title": "Invalid request",
          "status": 400,
          "detail": "The request could not be processed."
        }
        """;

    BACKEND.stubFor(
        post(urlPathEqualTo("/api/v1/projects"))
            .willReturn(
                aResponse()
                    .withStatus(400)
                    .withHeader("Content-Type", "application/problem+json")
                    .withBody(problemBody)));

    client
        .post()
        .uri("/api/v1/projects")
        .contentType(MediaType.APPLICATION_JSON)
        .bodyValue("{\"name\":\"garage\"}")
        .exchange()
        .expectStatus()
        .isBadRequest()
        .expectHeader()
        .contentTypeCompatibleWith(MediaType.APPLICATION_PROBLEM_JSON)
        .expectBody()
        .jsonPath("$.title")
        .isEqualTo("Invalid request")
        .jsonPath("$.status")
        .isEqualTo(400)
        .jsonPath("$.detail")
        .isEqualTo("The request could not be processed.");
  }

  @Test
  void unmatchedPathIsRejectedWithoutContactingBackend() {
    client.get().uri("/api/v1/unknown").exchange().expectStatus().isNotFound();

    // Call count at a system boundary: deciding what NOT to forward is the gateway's
    // observable behavior, not an implementation detail.
    BACKEND.verify(0, anyRequestedFor(anyUrl()));
  }
}
