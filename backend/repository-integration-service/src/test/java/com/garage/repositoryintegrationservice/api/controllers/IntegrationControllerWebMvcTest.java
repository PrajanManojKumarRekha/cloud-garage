package com.garage.repositoryintegrationservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.repositoryintegrationservice.api.dto.AuthorizationUrlResponse;
import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import com.garage.repositoryintegrationservice.api.dto.LinkedRepositoryResponse;
import com.garage.repositoryintegrationservice.connectintegration.service.AuthorizationStarter;
import com.garage.repositoryintegrationservice.connectintegration.service.IntegrationCompleter;
import com.garage.repositoryintegrationservice.connectintegration.service.IntegrationDisconnector;
import com.garage.repositoryintegrationservice.connectintegration.service.IntegrationLister;
import com.garage.repositoryintegrationservice.connectintegration.service.RepositoryLinker;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(IntegrationController.class)
class IntegrationControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID USER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID INTEGRATION_ID =
      UUID.fromString("33333333-3333-3333-3333-333333333333");
  private static final UUID REPOSITORY_ID = UUID.fromString("44444444-4444-4444-4444-444444444444");
  private static final String BASE = "/api/1/projects/{projectId}/integrations";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private AuthorizationStarter authorization;
  @MockitoBean private IntegrationCompleter completion;
  @MockitoBean private IntegrationLister listing;
  @MockitoBean private IntegrationDisconnector disconnection;
  @MockitoBean private RepositoryLinker repositoryLinking;

  @Test
  void listsIntegrations() {
    given(listing.list(PROJECT_ID, USER_ID))
        .willReturn(
            List.of(
                new IntegrationResponse(
                    INTEGRATION_ID, "source_control", "github", null, "active")));

    assertThat(mvc.get().uri(BASE, PROJECT_ID).header("X-User-Id", USER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$[0].provider")
        .isEqualTo("github");
  }

  @Test
  void returnsProviderAuthorizationUrl() {
    given(authorization.authorize(PROJECT_ID, USER_ID, "github"))
        .willReturn(
            new AuthorizationUrlResponse("https://github.com/login/oauth/authorize?state=abc"));

    assertThat(
            mvc.post()
                .uri(BASE + "/{provider}/authorize", PROJECT_ID, "github")
                .header("X-User-Id", USER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.authorizationUrl")
        .isEqualTo("https://github.com/login/oauth/authorize?state=abc");
  }

  @Test
  void completesOAuthCallback() {
    given(completion.complete(eq(PROJECT_ID), eq(USER_ID), eq("github"), any()))
        .willReturn(
            new IntegrationResponse(INTEGRATION_ID, "source_control", "github", null, "active"));

    assertThat(
            mvc.post()
                .uri(BASE + "/{provider}/callback", PROJECT_ID, "github")
                .header("X-User-Id", USER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"code\":\"oauth-code\",\"state\":\"state\"}"))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.status")
        .isEqualTo("active");
  }

  @Test
  void rejectsCallbackWithoutCodeAndState() {
    assertThat(
            mvc.post()
                .uri(BASE + "/{provider}/callback", PROJECT_ID, "github")
                .header("X-User-Id", USER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{}"))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.title").isEqualTo("Validation failed");
              assertThat(body).hasPath("$.errors.code");
              assertThat(body).hasPath("$.errors.state");
            });
    verify(completion, never()).complete(any(), any(), any(), any());
  }

  @Test
  void mapsInvalidOAuthStateToBadRequest() {
    given(completion.complete(eq(PROJECT_ID), eq(USER_ID), eq("github"), any()))
        .willThrow(new InvalidRequestException("Invalid or expired state"));

    assertThat(
            mvc.post()
                .uri(BASE + "/{provider}/callback", PROJECT_ID, "github")
                .header("X-User-Id", USER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"code\":\"oauth-code\",\"state\":\"state\"}"))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.detail")
        .isEqualTo("Invalid or expired state");
  }

  @Test
  void linksRepository() {
    given(repositoryLinking.link(eq(PROJECT_ID), eq(USER_ID), eq("github"), any()))
        .willReturn(
            new LinkedRepositoryResponse(
                REPOSITORY_ID,
                "cloud-garage",
                "https://github.com/example/cloud-garage",
                "github",
                "main"));

    assertThat(
            mvc.put()
                .uri(BASE + "/{provider}/repository", PROJECT_ID, "github")
                .header("X-User-Id", USER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"fullName\":\"example/cloud-garage\"}"))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.defaultBranch")
        .isEqualTo("main");
  }

  @Test
  void rejectsMalformedRepositoryName() {
    assertThat(
            mvc.put()
                .uri(BASE + "/{provider}/repository", PROJECT_ID, "github")
                .header("X-User-Id", USER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"fullName\":\"../secrets\"}"))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .hasPath("$.errors.fullName");
    verify(repositoryLinking, never()).link(any(), any(), any(), any());
  }

  @Test
  void disconnectsIntegration() {
    assertThat(
            mvc.delete()
                .uri(BASE + "/{provider}", PROJECT_ID, "github")
                .header("X-User-Id", USER_ID.toString()))
        .hasStatus(HttpStatus.NO_CONTENT);

    verify(disconnection).disconnect(PROJECT_ID, USER_ID, "github");
  }

  @Test
  void requiresResolvedUserHeader() {
    assertThat(mvc.get().uri(BASE, PROJECT_ID))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.detail")
        .isEqualTo("Required request header 'X-User-Id' is missing");
  }
}
