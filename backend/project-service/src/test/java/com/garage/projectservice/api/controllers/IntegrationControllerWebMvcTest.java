package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;

import com.garage.projectservice.api.dto.AuthorizationUrlResponse;
import com.garage.projectservice.api.dto.IntegrationResponse;
import com.garage.projectservice.api.dto.LinkedRepositoryResponse;
import com.garage.projectservice.connectintegration.dto.CallbackRequest;
import com.garage.projectservice.connectintegration.service.AuthorizeIntegrationService;
import com.garage.projectservice.connectintegration.service.CompleteIntegrationService;
import com.garage.projectservice.connectintegration.service.DisconnectIntegrationService;
import com.garage.projectservice.connectintegration.service.LinkRepositoryService;
import com.garage.projectservice.connectintegration.service.ListIntegrationsService;
import com.garage.projectservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.projectservice.shared.exceptions.ProviderCommunicationException;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(IntegrationController.class)
class IntegrationControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID INTEGRATION_ID =
      UUID.fromString("33333333-3333-3333-3333-333333333333");
  private static final String BASE = "/api/1/projects/{projectId}/integrations";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private AuthorizeIntegrationService authorizeIntegrationService;

  @MockitoBean private CompleteIntegrationService completeIntegrationService;

  @MockitoBean private LinkRepositoryService linkRepositoryService;

  @MockitoBean private DisconnectIntegrationService disconnectIntegrationService;

  @MockitoBean private ListIntegrationsService listIntegrationsService;

  @Test
  void listsIntegrations() {
    given(listIntegrationsService.list(PROJECT_ID, OWNER_ID))
        .willReturn(
            List.of(
                new IntegrationResponse(
                    INTEGRATION_ID, "source_control", "github", null, "active")));

    assertThat(mvc.get().uri(BASE, PROJECT_ID).header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$[0].provider")
        .isEqualTo("github");
  }

  @Test
  void returnsTheProviderAuthorizationUrl() {
    given(authorizeIntegrationService.authorize(PROJECT_ID, OWNER_ID, "github"))
        .willReturn(
            new AuthorizationUrlResponse("https://github.com/login/oauth/authorize?state=abc"));

    assertThat(
            mvc.post()
                .uri(BASE + "/{provider}/authorize", PROJECT_ID, "github")
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.authorizationUrl")
        .isEqualTo("https://github.com/login/oauth/authorize?state=abc");
  }

  @Test
  void completesTheCallback() {
    given(completeIntegrationService.complete(eq(PROJECT_ID), eq(OWNER_ID), eq("github"), any()))
        .willReturn(
            new IntegrationResponse(INTEGRATION_ID, "source_control", "github", null, "active"));

    assertThat(
            mvc.post()
                .uri(BASE + "/{provider}/callback", PROJECT_ID, "github")
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"code\":\"abc\",\"state\":\"xyz\"}"))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.status")
        .isEqualTo("active");

    ArgumentCaptor<CallbackRequest> captor = ArgumentCaptor.forClass(CallbackRequest.class);
    verify(completeIntegrationService)
        .complete(eq(PROJECT_ID), eq(OWNER_ID), eq("github"), captor.capture());
    assertThat(captor.getValue().code()).isEqualTo("abc");
    assertThat(captor.getValue().state()).isEqualTo("xyz");
  }

  @Test
  void rejectsACallbackWithoutCodeOrState() {
    assertThat(
            mvc.post()
                .uri(BASE + "/{provider}/callback", PROJECT_ID, "github")
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"code\":\" \"}"))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.title").isEqualTo("Validation failed");
              assertThat(body).hasPath("$.errors.code");
              assertThat(body).hasPath("$.errors.state");
            });
    verify(completeIntegrationService, never()).complete(any(), any(), any(), any());
  }

  @Test
  void acceptsALongBitbucketStyleCode() {
    given(completeIntegrationService.complete(any(), any(), any(), any()))
        .willReturn(
            new IntegrationResponse(INTEGRATION_ID, "source_control", "bitbucket", null, "active"));

    assertThat(
            mvc.post()
                .uri(BASE + "/{provider}/callback", PROJECT_ID, "bitbucket")
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"code\":\"%s\",\"state\":\"xyz\"}".formatted("a".repeat(1100))))
        .hasStatusOk();
  }

  @Test
  void linksARepository() {
    given(linkRepositoryService.link(eq(PROJECT_ID), eq(OWNER_ID), eq("github"), any()))
        .willReturn(
            new LinkedRepositoryResponse(
                UUID.randomUUID(),
                "hello-world",
                "https://github.com/octocat/hello-world",
                "github",
                "main"));

    assertThat(
            mvc.put()
                .uri(BASE + "/{provider}/repository", PROJECT_ID, "github")
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"fullName\":\"octocat/hello-world\"}"))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.defaultBranch")
        .isEqualTo("main");
  }

  @Test
  void rejectsAMalformedRepositoryName() {
    assertThat(
            mvc.put()
                .uri(BASE + "/{provider}/repository", PROJECT_ID, "github")
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"fullName\":\"../secrets\"}"))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .hasPath("$.errors.fullName");
    verify(linkRepositoryService, never()).link(any(), any(), any(), any());
  }

  @Test
  void disconnects() {
    assertThat(
            mvc.delete()
                .uri(BASE + "/{provider}", PROJECT_ID, "github")
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NO_CONTENT);
    verify(disconnectIntegrationService).disconnect(PROJECT_ID, OWNER_ID, "github");
  }

  @Test
  void mapsAMissingIntegrationToNotFound() {
    given(linkRepositoryService.link(any(), any(), any(), any()))
        .willThrow(new IntegrationNotFoundException());

    assertThat(linkRequest())
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Integration not found");
  }

  @Test
  void mapsAProviderOutageToBadGateway() {
    given(linkRepositoryService.link(any(), any(), any(), any()))
        .willThrow(new ProviderCommunicationException("timed out", new RuntimeException()));

    assertThat(linkRequest())
        .hasStatus(HttpStatus.BAD_GATEWAY)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Provider unavailable");
  }

  @Test
  void requiresTheOwnerHeader() {
    assertThat(mvc.get().uri(BASE, PROJECT_ID)).hasStatus(HttpStatus.BAD_REQUEST);
    verifyNoInteractions(listIntegrationsService);
  }

  private MockMvcTester.MockMvcRequestBuilder linkRequest() {
    return mvc.put()
        .uri(BASE + "/{provider}/repository", PROJECT_ID, "github")
        .header("X-User-Id", OWNER_ID.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .content("{\"fullName\":\"octocat/hello-world\"}");
  }
}
