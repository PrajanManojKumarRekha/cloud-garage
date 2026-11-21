package com.garage.apigateway.routing;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;

import com.garage.apigateway.support.AbstractGatewayTest;
import org.junit.jupiter.api.Test;

class RepositoryIntegrationServiceRoutingTest extends AbstractGatewayTest {

  private static final String PROJECT_ID = "22222222-2222-2222-2222-222222222222";

  @Test
  void integrationReadsReachRepositoryIntegrationServiceWithResolvedUser() {
    String path = "/api/v1/projects/" + PROJECT_ID + "/integrations";
    REPOSITORY_BACKEND.stubFor(
        get(urlPathEqualTo(path))
            .willReturn(
                aResponse()
                    .withStatus(200)
                    .withHeader("Content-Type", "application/json")
                    .withBody("[]")));

    client.get().uri(path).exchange().expectStatus().isOk();

    REPOSITORY_BACKEND.verify(
        getRequestedFor(urlPathEqualTo(path)).withHeader("X-User-Id", equalTo(RESOLVED_USER_ID)));
  }

  @Test
  void integrationWritesKeepTheirOriginalPath() {
    String path = "/api/v1/projects/" + PROJECT_ID + "/integrations/github/authorize";
    REPOSITORY_BACKEND.stubFor(
        post(urlPathEqualTo(path))
            .willReturn(
                aResponse()
                    .withStatus(200)
                    .withHeader("Content-Type", "application/json")
                    .withBody("{\"authorizationUrl\":\"https://github.example/authorize\"}")));

    client.post().uri(path).exchange().expectStatus().isOk();

    REPOSITORY_BACKEND.verify(1, postRequestedFor(urlPathEqualTo(path)));
  }
}
