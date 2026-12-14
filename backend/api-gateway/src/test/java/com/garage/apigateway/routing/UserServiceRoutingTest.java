package com.garage.apigateway.routing;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.equalToJson;
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.put;
import static com.github.tomakehurst.wiremock.client.WireMock.putRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;

import com.garage.apigateway.support.AbstractGatewayTest;
import com.garage.apigateway.support.TestJwtDecoderConfig;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;

class UserServiceRoutingTest extends AbstractGatewayTest {

  @Test
  void registrationForwardsBodyAndOriginalBearerToken() {
    BACKEND.stubFor(
        post(urlPathEqualTo("/api/v1/users"))
            .willReturn(
                aResponse()
                    .withStatus(201)
                    .withHeader("Content-Type", "application/json")
                    .withBody(
                        """
                        {"id":"78d99cff-1f3d-4de4-a3eb-5ef2c2cab568",\
                        "email":"driver@example.com","displayName":"Garage Driver"}
                        """)));

    client
        .post()
        .uri("/api/v1/users")
        .contentType(MediaType.APPLICATION_JSON)
        .bodyValue("{\"email\":\"driver@example.com\",\"displayName\":\"Garage Driver\"}")
        .exchange()
        .expectStatus()
        .isCreated()
        .expectBody()
        .jsonPath("$.email")
        .isEqualTo("driver@example.com");

    BACKEND.verify(
        postRequestedFor(urlPathEqualTo("/api/v1/users"))
            .withHeader(
                HttpHeaders.AUTHORIZATION, equalTo("Bearer " + TestJwtDecoderConfig.VALID_TOKEN))
            .withRequestBody(
                equalToJson(
                    "{\"email\":\"driver@example.com\",\"displayName\":\"Garage Driver\"}")));
  }

  @Test
  void provisioningRouteForwardsPutWithoutIdentityResolutionRecursion() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(
                aResponse()
                    .withStatus(200)
                    .withHeader("Content-Type", "application/json")
                    .withBody(
                        "{\"id\":\""
                            + RESOLVED_USER_ID
                            + "\",\"email\":\"driver@example.com\","
                            + "\"displayName\":\"Garage Driver\"}")));

    client.put().uri("/api/v1/users/me").exchange().expectStatus().isOk();

    BACKEND.verify(
        1,
        putRequestedFor(urlPathEqualTo("/api/v1/users/me"))
            .withHeader(
                HttpHeaders.AUTHORIZATION, equalTo("Bearer " + TestJwtDecoderConfig.VALID_TOKEN)));
  }
}
