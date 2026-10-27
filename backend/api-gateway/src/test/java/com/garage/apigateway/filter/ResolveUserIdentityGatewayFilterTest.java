package com.garage.apigateway.filter;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.anyRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.anyUrl;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.put;
import static com.github.tomakehurst.wiremock.client.WireMock.putRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;
import static org.assertj.core.api.Assertions.assertThat;

import com.garage.apigateway.support.AbstractGatewayTest;
import com.garage.apigateway.support.TestJwtDecoderConfig;
import java.time.Duration;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;

class ResolveUserIdentityGatewayFilterTest extends AbstractGatewayTest {

  @Test
  void successfulResolutionForwardsGarageUuidAndOriginalBearerToken() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects")).willReturn(aResponse().withStatus(200)));

    client
        .get()
        .uri("/api/v1/projects")
        .header(UserIdHeaderFilter.USER_ID_HEADER, "00000000-0000-0000-0000-000000000001")
        .header("X-Auth0-Issuer", "https://attacker.example/")
        .header("X-Auth0-Sub", "auth0|attacker")
        .exchange()
        .expectStatus()
        .isOk();

    BACKEND.verify(
        putRequestedFor(urlPathEqualTo("/api/v1/users/me"))
            .withHeader(
                HttpHeaders.AUTHORIZATION, equalTo("Bearer " + TestJwtDecoderConfig.VALID_TOKEN)));
    BACKEND.verify(
        getRequestedFor(urlPathEqualTo("/api/v1/projects"))
            .withHeader(UserIdHeaderFilter.USER_ID_HEADER, equalTo(RESOLVED_USER_ID)));
  }

  @Test
  void newlyProvisionedUserForwardsReturnedGarageUuid() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(
                aResponse()
                    .withStatus(HttpStatus.OK.value())
                    .withHeader("Content-Type", "application/json")
                    .withBody(
                        "{\"id\":\""
                            + RESOLVED_USER_ID
                            + "\",\"email\":\"new@example.com\",\"displayName\":\"New User\"}")));
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects")).willReturn(aResponse().withStatus(200)));

    client.get().uri("/api/v1/projects").exchange().expectStatus().isOk();

    BACKEND.verify(
        getRequestedFor(urlPathEqualTo("/api/v1/projects"))
            .withHeader(UserIdHeaderFilter.USER_ID_HEADER, equalTo(RESOLVED_USER_ID)));
  }

  @Test
  void missingVerifiedProfileClaimsReturnUnprocessableEntity() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(aResponse().withStatus(HttpStatus.UNPROCESSABLE_ENTITY.value())));

    client
        .get()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .value(status -> assertThat(status).isEqualTo(422))
        .expectBody()
        .jsonPath("$.code")
        .isEqualTo("PROFILE_CLAIMS_REQUIRED");

    BACKEND.verify(0, getRequestedFor(urlPathEqualTo("/api/v1/projects")));
  }

  @Test
  void userServiceAuthenticationRejectionReturnsUnauthorized() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(aResponse().withStatus(HttpStatus.UNAUTHORIZED.value())));

    client
        .get()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .isUnauthorized()
        .expectBody()
        .jsonPath("$.code")
        .isEqualTo("UNAUTHORIZED");

    BACKEND.verify(0, getRequestedFor(urlPathEqualTo("/api/v1/projects")));
  }

  @Test
  void deletingUserIsRejectedWithoutCallingProjectService() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(aResponse().withStatus(HttpStatus.CONFLICT.value())));

    client
        .post()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .isEqualTo(HttpStatus.CONFLICT)
        .expectBody()
        .jsonPath("$.code")
        .isEqualTo("ACCOUNT_DELETION_IN_PROGRESS");

    BACKEND.verify(0, com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor(
        urlPathEqualTo("/api/v1/projects")));
  }

  @Test
  void deletingStatusInSuccessfulResponseIsRejectedDefensively() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(
                aResponse()
                    .withStatus(HttpStatus.OK.value())
                    .withHeader("Content-Type", "application/json")
                    .withBody(
                        "{\"id\":\""
                            + RESOLVED_USER_ID
                            + "\",\"email\":\"user@example.com\","
                            + "\"displayName\":\"User\",\"status\":\"DELETING\"}")));

    client
        .post()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .isEqualTo(HttpStatus.CONFLICT);

    BACKEND.verify(0, com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor(
        urlPathEqualTo("/api/v1/projects")));
  }

  @Test
  void userServiceServerFailureReturnsServiceUnavailableWithoutCallingProjectService() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(aResponse().withStatus(HttpStatus.INTERNAL_SERVER_ERROR.value())));

    client
        .get()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .isEqualTo(HttpStatus.SERVICE_UNAVAILABLE)
        .expectBody()
        .jsonPath("$.code")
        .isEqualTo("SERVICE_UNAVAILABLE");

    BACKEND.verify(0, getRequestedFor(urlPathEqualTo("/api/v1/projects")));
  }

  @Test
  void userServiceTimeoutReturnsServiceUnavailable() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(
                aResponse()
                    .withFixedDelay((int) Duration.ofSeconds(3).toMillis())
                    .withStatus(HttpStatus.OK.value())
                    .withHeader("Content-Type", "application/json")
                    .withBody("{\"id\":\"" + RESOLVED_USER_ID + "\"}")));

    client
        .get()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .isEqualTo(HttpStatus.SERVICE_UNAVAILABLE)
        .expectBody()
        .jsonPath("$.code")
        .isEqualTo("SERVICE_UNAVAILABLE");
  }

  @Test
  void invalidJwtNeverReachesUserOrProjectService() {
    client
        .mutate()
        .defaultHeader(HttpHeaders.AUTHORIZATION, "Bearer invalid-token")
        .build()
        .get()
        .uri("/api/v1/projects")
        .exchange()
        .expectStatus()
        .isUnauthorized();

    BACKEND.verify(0, anyRequestedFor(anyUrl()));
  }
}
