package com.garage.apigateway.support;

import com.github.tomakehurst.wiremock.WireMockServer;
import com.github.tomakehurst.wiremock.core.WireMockConfiguration;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
public abstract class AbstractGatewayTest {

  protected static final WireMockServer BACKEND =
      new WireMockServer(WireMockConfiguration.options().dynamicPort());

  static {
    BACKEND.start();
  }

  @DynamicPropertySource
  static void backendUri(DynamicPropertyRegistry registry) {
    registry.add("PROJECT_SERVICE_URI", () -> "http://localhost:" + BACKEND.port());
  }

  @LocalServerPort private int port;

  protected WebTestClient client;

  @BeforeEach
  void setUpClient() {
    client = WebTestClient.bindToServer().baseUrl("http://localhost:" + port).build();
  }

  @AfterEach
  void resetStubs() {
    BACKEND.resetAll();
  }
}
