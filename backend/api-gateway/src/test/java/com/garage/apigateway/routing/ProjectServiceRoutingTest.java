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

import com.github.tomakehurst.wiremock.WireMockServer;
import com.github.tomakehurst.wiremock.core.WireMockConfiguration;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class ProjectServiceRoutingTest {

  private static final WireMockServer BACKEND =
      new WireMockServer(WireMockConfiguration.options().dynamicPort());

  static {
    BACKEND.start();
  }

  @DynamicPropertySource
  static void backendUri(DynamicPropertyRegistry registry) {
    registry.add("PROJECT_SERVICE_URI", () -> "http://localhost:" + BACKEND.port());
  }

  @LocalServerPort private int port;

  private WebTestClient client;

  @BeforeEach
  void setUp() {
    client = WebTestClient.bindToServer().baseUrl("http://localhost:" + port).build();
  }

  @AfterEach
  void resetStubs() {
    BACKEND.resetAll();
  }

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

  @Test
  void unmatchedPathIsRejectedWithoutContactingBackend() {
    client.get().uri("/api/v1/unknown").exchange().expectStatus().isNotFound();

    // Call count at a system boundary: deciding what NOT to forward is the gateway's
    // observable behavior, not an implementation detail.
    BACKEND.verify(0, anyRequestedFor(anyUrl()));
  }
}
