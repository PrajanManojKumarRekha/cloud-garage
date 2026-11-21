package com.garage.apigateway.support;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.put;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;

import com.github.tomakehurst.wiremock.WireMockServer;
import com.github.tomakehurst.wiremock.core.WireMockConfiguration;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(
    webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
    properties = {"JWT_ISSUER_URI=https://issuer.example/", "JWT_AUDIENCE=garage-api"})
@Import(TestJwtDecoderConfig.class)
public abstract class AbstractGatewayTest {

  public static final String RESOLVED_USER_ID = "78d99cff-1f3d-4de4-a3eb-5ef2c2cab568";

  protected static final WireMockServer BACKEND =
      new WireMockServer(WireMockConfiguration.options().dynamicPort());
  protected static final WireMockServer REPOSITORY_BACKEND =
      new WireMockServer(WireMockConfiguration.options().dynamicPort());

  static {
    BACKEND.start();
    REPOSITORY_BACKEND.start();
  }

  @DynamicPropertySource
  static void backendUri(DynamicPropertyRegistry registry) {
    registry.add("PROJECT_SERVICE_URI", () -> "http://localhost:" + BACKEND.port());
    registry.add(
        "REPOSITORY_INTEGRATION_SERVICE_URI",
        () -> "http://localhost:" + REPOSITORY_BACKEND.port());
    registry.add("USER_SERVICE_URI", () -> "http://localhost:" + BACKEND.port());
  }

  @LocalServerPort private int port;

  protected WebTestClient client;

  @BeforeEach
  void setUpClient() {
    BACKEND.stubFor(
        put(urlPathEqualTo("/api/v1/users/me"))
            .willReturn(
                aResponse()
                    .withStatus(200)
                    .withHeader("Content-Type", "application/json")
                    .withBody("{\"id\":\"" + RESOLVED_USER_ID + "\"}")));

    client =
        WebTestClient.bindToServer()
            .baseUrl("http://localhost:" + port)
            .defaultHeader(HttpHeaders.AUTHORIZATION, "Bearer " + TestJwtDecoderConfig.VALID_TOKEN)
            .build();
  }

  @AfterEach
  void resetStubs() {
    BACKEND.resetAll();
    REPOSITORY_BACKEND.resetAll();
  }
}
