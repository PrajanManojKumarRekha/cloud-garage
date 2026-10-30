package com.garage.userservice.api.controllers;

import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.garage.userservice.domain.model.User;
import com.garage.userservice.repository.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.test.web.servlet.MockMvc;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.utility.DockerImageName;

@Testcontainers
@AutoConfigureMockMvc
@SpringBootTest(
    properties = {
      "JWT_ISSUER_URI=https://issuer.example/",
      "JWT_AUDIENCE=garage-api",
      "spring.security.oauth2.resourceserver.jwt.jwk-set-uri=https://issuer.example/.well-known/jwks.json"
    })
class CurrentUserRetrievalIntegrationTest {

  private static final String ISSUER = "https://garage.us.auth0.com/";
  private static final String SUBJECT = "auth0|alice";

  @Container @ServiceConnection
  static final PostgreSQLContainer<?> POSTGRES =
      new PostgreSQLContainer<>(DockerImageName.parse("postgres:17-alpine"));

  @Autowired private MockMvc mvc;

  @Autowired private UserRepository repository;

  @BeforeEach
  void clearUsers() {
    repository.deleteAll();
  }

  @Test
  void returnsCurrentUserStoredInPostgres() throws Exception {
    User user = repository.saveAndFlush(new User(ISSUER, SUBJECT, "alice@example.com", "Alice"));

    mvc.perform(
            get("/api/v1/users/me").with(jwt().jwt(token -> token.issuer(ISSUER).subject(SUBJECT))))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.id").value(user.getId().toString()))
        .andExpect(jsonPath("$.email").value("alice@example.com"))
        .andExpect(jsonPath("$.displayName").value("Alice"))
        .andExpect(jsonPath("$.status").value("ACTIVE"));
  }

  @Test
  void returnsNotFoundWhenCurrentUserIsNotStoredInPostgres() throws Exception {
    mvc.perform(
            get("/api/v1/users/me")
                .with(jwt().jwt(token -> token.issuer(ISSUER).subject("auth0|missing"))))
        .andExpect(status().isNotFound())
        .andExpect(jsonPath("$.code").value("USER_NOT_FOUND"))
        .andExpect(
            jsonPath("$.message")
                .value("No Garage account exists for this authenticated identity"));
  }
}
