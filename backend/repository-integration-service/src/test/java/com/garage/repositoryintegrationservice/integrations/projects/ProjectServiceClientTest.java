package com.garage.repositoryintegrationservice.integrations.projects;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.http.HttpMethod.GET;
import static org.springframework.http.HttpMethod.PUT;
import static org.springframework.test.web.client.ExpectedCount.once;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.jsonPath;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withResourceNotFound;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class ProjectServiceClientTest {

  private static final UUID PROJECT_ID = UUID.fromString("10000000-0000-0000-0000-000000000001");
  private static final UUID USER_ID = UUID.fromString("20000000-0000-0000-0000-000000000002");
  private MockRestServiceServer server;
  private ProjectServiceClient client;

  @BeforeEach
  void setUp() {
    RestClient.Builder builder = RestClient.builder().baseUrl("http://project-service:8080");
    server = MockRestServiceServer.bindTo(builder).build();
    client = new ProjectServiceClient(builder.build(), "test-secret");
  }

  @Test
  void verifiesAccessThroughProjectService() {
    server
        .expect(
            once(),
            requestTo(
                "http://project-service:8080/internal/v1/projects/"
                    + PROJECT_ID
                    + "/can-access?userId="
                    + USER_ID))
        .andExpect(method(GET))
        .andExpect(header("X-Internal-Secret", "test-secret"))
        .andRespond(withSuccess("{\"canAccess\":true}", MediaType.APPLICATION_JSON));

    assertThat(client.canAccess(PROJECT_ID, USER_ID)).isTrue();
    server.verify();
  }

  @Test
  void deniesAccessWhenProjectServiceReturnsFalse() {
    server
        .expect(requestTo(org.hamcrest.Matchers.any(String.class)))
        .andRespond(withSuccess("{\"canAccess\":false}", MediaType.APPLICATION_JSON));

    assertThat(client.canAccess(PROJECT_ID, USER_ID)).isFalse();
  }

  @Test
  void failsClosedWhenProjectServiceCallFails() {
    server
        .expect(requestTo(org.hamcrest.Matchers.any(String.class)))
        .andRespond(withResourceNotFound());

    assertThatThrownBy(() -> client.canAccess(PROJECT_ID, USER_ID))
        .isInstanceOf(ProjectServiceUnavailableException.class);
  }

  @Test
  void sendsLinkedRepositoryMetadataToProjectService() {
    UUID repositoryId = UUID.randomUUID();
    server
        .expect(
            requestTo(
                "http://project-service:8080/internal/v1/projects/"
                    + PROJECT_ID
                    + "/repositories/"
                    + repositoryId))
        .andExpect(method(PUT))
        .andExpect(header("X-Internal-Secret", "test-secret"))
        .andExpect(jsonPath("$.name").value("garage"))
        .andExpect(jsonPath("$.provider").value("github"))
        .andRespond(withSuccess());

    client.saveRepository(
        PROJECT_ID,
        new RepositoryMetadata(
            repositoryId, "garage", "https://github.com/example/garage", "github", "main"));

    server.verify();
  }
}
