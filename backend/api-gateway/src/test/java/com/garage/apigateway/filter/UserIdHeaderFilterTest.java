package com.garage.apigateway.filter;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;

import com.garage.apigateway.support.AbstractGatewayTest;
import org.junit.jupiter.api.Test;

class UserIdHeaderFilterTest extends AbstractGatewayTest {

  @Test
  void resolvedGarageUserIdReplacesClientSuppliedUserId() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects")).willReturn(aResponse().withStatus(200)));

    client
        .get()
        .uri("/api/v1/projects")
        .header(UserIdHeaderFilter.USER_ID_HEADER, "spoofed-by-client")
        .exchange()
        .expectStatus()
        .isOk();

    BACKEND.verify(
        getRequestedFor(urlPathEqualTo("/api/v1/projects"))
            .withHeader(
                UserIdHeaderFilter.USER_ID_HEADER, equalTo(AbstractGatewayTest.RESOLVED_USER_ID)));
  }
}
