package com.garage.apigateway.routing;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.anyRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.anyUrl;
import static com.github.tomakehurst.wiremock.client.WireMock.containing;
import static com.github.tomakehurst.wiremock.client.WireMock.delete;
import static com.github.tomakehurst.wiremock.client.WireMock.deleteRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.equalToJson;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.put;
import static com.github.tomakehurst.wiremock.client.WireMock.putRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathMatching;

import com.garage.apigateway.support.AbstractGatewayTest;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;

class RepositoryIntegrationServiceRoutingTest extends AbstractGatewayTest {

  private static final String PROJECT_ID = "22222222-2222-2222-2222-222222222222";
  private static final String INTEGRATIONS = "/api/v1/projects/" + PROJECT_ID + "/integrations";
  private static final String CALLBACK_BODY = "{\"code\":\"oauth-code\",\"state\":\"oauth-state\"}";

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

  // Route order is the behavior under test: the general project-service route must not win.
  @Test
  void integrationRequestsNeverReachProjectService() {
    REPOSITORY_BACKEND.stubFor(
        get(urlPathEqualTo(INTEGRATIONS)).willReturn(aResponse().withStatus(200)));

    client.get().uri(INTEGRATIONS).exchange().expectStatus().isOk();

    // BACKEND also answers /api/v1/users/me for identity resolution, so only project paths count.
    BACKEND.verify(0, anyRequestedFor(urlPathMatching("/api/v1/projects.*")));
  }

  @Test
  void otherProjectPathsStillReachProjectService() {
    String path = "/api/v1/projects/" + PROJECT_ID;
    BACKEND.stubFor(get(urlPathEqualTo(path)).willReturn(aResponse().withStatus(200)));

    client.get().uri(path).exchange().expectStatus().isOk();

    REPOSITORY_BACKEND.verify(0, anyRequestedFor(anyUrl()));
  }

  @Test
  void callbackForwardsBodyAndContentType() {
    String path = INTEGRATIONS + "/github/callback";
    REPOSITORY_BACKEND.stubFor(post(urlPathEqualTo(path)).willReturn(aResponse().withStatus(200)));

    client
        .post()
        .uri(path)
        .contentType(MediaType.APPLICATION_JSON)
        .bodyValue(CALLBACK_BODY)
        .exchange()
        .expectStatus()
        .isOk();

    REPOSITORY_BACKEND.verify(
        postRequestedFor(urlPathEqualTo(path))
            .withHeader("Content-Type", containing("application/json"))
            .withRequestBody(equalToJson(CALLBACK_BODY)));
  }

  @Test
  void linkAndDisconnectReachRepositoryIntegrationService() {
    String provider = INTEGRATIONS + "/bitbucket";
    REPOSITORY_BACKEND.stubFor(
        put(urlPathEqualTo(provider + "/repository")).willReturn(aResponse().withStatus(200)));
    REPOSITORY_BACKEND.stubFor(
        delete(urlPathEqualTo(provider)).willReturn(aResponse().withStatus(204)));

    client
        .put()
        .uri(provider + "/repository")
        .contentType(MediaType.APPLICATION_JSON)
        .bodyValue("{\"fullName\":\"workspace/repo\"}")
        .exchange()
        .expectStatus()
        .isOk();
    client.delete().uri(provider).exchange().expectStatus().isNoContent();

    REPOSITORY_BACKEND.verify(1, putRequestedFor(urlPathEqualTo(provider + "/repository")));
    REPOSITORY_BACKEND.verify(1, deleteRequestedFor(urlPathEqualTo(provider)));
  }

  @Test
  void clientSuppliedUserIdIsReplaced() {
    REPOSITORY_BACKEND.stubFor(
        get(urlPathEqualTo(INTEGRATIONS)).willReturn(aResponse().withStatus(200)));

    client
        .get()
        .uri(INTEGRATIONS)
        .header("X-User-Id", "spoofed-by-client")
        .exchange()
        .expectStatus()
        .isOk();

    REPOSITORY_BACKEND.verify(
        getRequestedFor(urlPathEqualTo(INTEGRATIONS))
            .withHeader("X-User-Id", equalTo(RESOLVED_USER_ID)));
  }

  // A retried callback would replay a single-use OAuth code and state.
  @Test
  void callbackIsNotRetriedOnServerError() {
    String path = INTEGRATIONS + "/github/callback";
    REPOSITORY_BACKEND.stubFor(post(urlPathEqualTo(path)).willReturn(aResponse().withStatus(500)));

    client
        .post()
        .uri(path)
        .contentType(MediaType.APPLICATION_JSON)
        .bodyValue(CALLBACK_BODY)
        .exchange()
        .expectStatus()
        .is5xxServerError();

    REPOSITORY_BACKEND.verify(1, postRequestedFor(urlPathEqualTo(path)));
  }
}
