package com.garage.repositoryintegrationservice.integrations.projects;

import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withException;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import java.io.IOException;
import java.net.URI;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class ProjectAccessClientTest {

  private static final URI PROJECT_SERVICE = URI.create("http://project-service:8080");
  private static final String SECRET = "shared-secret";
  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID USER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final String CAN_ACCESS_URL =
      "http://project-service:8080/internal/v1/projects/"
          + PROJECT_ID
          + "/can-access?userId="
          + USER_ID;

  private RestClient.Builder builder;
  private MockRestServiceServer server;
  private ProjectAccessClient client;

  @BeforeEach
  void setUp() {
    builder = RestClient.builder();
    server = MockRestServiceServer.bindTo(builder).build();
    client = new ProjectAccessClient(PROJECT_SERVICE, SECRET, builder.build());
  }

  @Test
  void passesWhenProjectServiceSaysTheUserOwnsTheProject() {
    server
        .expect(requestTo(CAN_ACCESS_URL))
        .andExpect(method(HttpMethod.GET))
        .andExpect(header("X-Internal-Secret", SECRET))
        .andExpect(header(HttpHeaders.ACCEPT, MediaType.APPLICATION_JSON_VALUE))
        .andRespond(withSuccess("{\"canAccess\":true}", MediaType.APPLICATION_JSON));

    assertThatCode(() -> client.requireOwned(PROJECT_ID, USER_ID)).doesNotThrowAnyException();
    server.verify();
  }

  @Test
  void treatsAProjectTheUserDoesNotOwnAsNotFound() {
    server
        .expect(requestTo(CAN_ACCESS_URL))
        .andRespond(withSuccess("{\"canAccess\":false}", MediaType.APPLICATION_JSON));

    assertThatThrownBy(() -> client.requireOwned(PROJECT_ID, USER_ID))
        .isInstanceOf(ProjectNotFoundException.class);
  }

  @Test
  void worksWhenTheConfiguredAddressEndsWithASlash() {
    ProjectAccessClient slashed =
        new ProjectAccessClient(
            URI.create("http://project-service:8080/"), SECRET, builder.build());
    server
        .expect(requestTo(CAN_ACCESS_URL))
        .andRespond(withSuccess("{\"canAccess\":true}", MediaType.APPLICATION_JSON));

    assertThatCode(() -> slashed.requireOwned(PROJECT_ID, USER_ID)).doesNotThrowAnyException();
    server.verify();
  }

  @Test
  void neverCallsProjectServiceWithoutASecret() {
    for (String missing : new String[] {null, "", "  "}) {
      ProjectAccessClient unconfigured =
          new ProjectAccessClient(PROJECT_SERVICE, missing, builder.build());

      assertThatThrownBy(() -> unconfigured.requireOwned(PROJECT_ID, USER_ID))
          .as(String.valueOf(missing))
          .isInstanceOf(ProjectServiceUnavailableException.class);
    }
    server.verify();
  }

  @Test
  void reportsARefusedSecretAsUnavailable() {
    for (HttpStatus status :
        new HttpStatus[] {HttpStatus.UNAUTHORIZED, HttpStatus.SERVICE_UNAVAILABLE}) {
      server.reset();
      server.expect(requestTo(CAN_ACCESS_URL)).andRespond(withStatus(status));

      assertThatThrownBy(() -> client.requireOwned(PROJECT_ID, USER_ID))
          .as(status.toString())
          .isInstanceOf(ProjectServiceUnavailableException.class)
          .hasMessageNotContaining(SECRET);
    }
  }

  @Test
  void reportsOtherErrorAnswersAsUnavailable() {
    for (HttpStatusCode status :
        new HttpStatusCode[] {
          HttpStatus.BAD_REQUEST, HttpStatus.NOT_FOUND, HttpStatusCode.valueOf(555)
        }) {
      server.reset();
      server.expect(requestTo(CAN_ACCESS_URL)).andRespond(withStatus(status));

      assertThatThrownBy(() -> client.requireOwned(PROJECT_ID, USER_ID))
          .as(status.toString())
          .isInstanceOf(ProjectServiceUnavailableException.class);
    }
    server.reset();
    server.expect(requestTo(CAN_ACCESS_URL)).andRespond(withServerError());
    assertThatThrownBy(() -> client.requireOwned(PROJECT_ID, USER_ID))
        .isInstanceOf(ProjectServiceUnavailableException.class);
  }

  @Test
  void reportsAnUnreachableProjectServiceAsUnavailable() {
    server
        .expect(requestTo(CAN_ACCESS_URL))
        .andRespond(withException(new IOException("Connection refused")));

    assertThatThrownBy(() -> client.requireOwned(PROJECT_ID, USER_ID))
        .isInstanceOf(ProjectServiceUnavailableException.class);
  }

  @Test
  void reportsAnAnswerWithoutADecisionAsUnavailable() {
    for (String body : new String[] {"{}", "{\"canAccess\":null}", "not json"}) {
      server.reset();
      server
          .expect(requestTo(CAN_ACCESS_URL))
          .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));

      assertThatThrownBy(() -> client.requireOwned(PROJECT_ID, USER_ID))
          .as(body)
          .isInstanceOf(ProjectServiceUnavailableException.class);
    }
  }
}
