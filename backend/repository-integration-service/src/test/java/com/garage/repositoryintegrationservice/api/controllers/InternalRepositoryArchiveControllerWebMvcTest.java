package com.garage.repositoryintegrationservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.repositoryintegrationservice.repositoryarchive.service.RepositoryArchiveService;
import com.garage.repositoryintegrationservice.shared.exceptions.ArchiveTooLargeException;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RefNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryNotFoundException;
import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/**
 * The HTTP contract the Diagnosis Service's archive client relies on: the path, the headers, the
 * body, and which status each failure becomes.
 */
@WebMvcTest(
    value = InternalRepositoryArchiveController.class,
    properties = "garage.internal.secret=test-secret")
class InternalRepositoryArchiveControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID REPOSITORY_ID = UUID.fromString("33333333-3333-3333-3333-333333333333");
  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final String SHA = "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d";
  private static final byte[] BODY = "tarball-bytes".getBytes(StandardCharsets.UTF_8);
  private static final String BASE =
      "/internal/v1/projects/" + PROJECT_ID + "/repositories/" + REPOSITORY_ID + "/archive";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private RepositoryArchiveService service;

  private MockMvcTester.MockMvcRequestBuilder get(String uri) {
    return mvc.get()
        .uri(uri)
        .header("X-User-Id", OWNER_ID.toString())
        .header("X-Internal-Secret", "test-secret");
  }

  private RepositoryArchiveService.Archive archive(String ref) {
    return new RepositoryArchiveService.Archive(
        new ByteArrayInputStream(BODY), BODY.length, SHA, ref, "github");
  }

  @Test
  void answersTheArchiveWithTheCommitItIs() throws Exception {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, "release"))
        .thenReturn(archive("release"));

    var result = get(BASE + "?ref=release").exchange();

    assertThat(result).hasStatus(HttpStatus.OK);
    assertThat(result.getResponse().getContentAsByteArray()).isEqualTo(BODY);
    assertThat(result.getResponse().getContentType()).isEqualTo("application/gzip");
    assertThat(result.getResponse().getContentLength()).isEqualTo(BODY.length);
    assertThat(result.getResponse().getHeader("X-Garage-Commit-Sha")).isEqualTo(SHA);
    assertThat(result.getResponse().getHeader("X-Garage-Resolved-Ref")).isEqualTo("release");
    assertThat(result.getResponse().getHeader("X-Garage-Provider")).isEqualTo("github");
  }

  @Test
  void passesNoRefOnWhenNoneIsGiven() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, null)).thenReturn(archive("main"));

    assertThat(get(BASE)).hasStatus(HttpStatus.OK);
    verify(service).open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, null);
  }

  @Test
  void requiresTheIdentityHeader() {
    assertThat(mvc.get().uri(BASE).header("X-Internal-Secret", "test-secret"))
        .hasStatus(HttpStatus.BAD_REQUEST);
    verifyNoInteractions(service);
  }

  @Test
  void answers400ForIdsThatAreNotUuids() {
    assertThat(get("/internal/v1/projects/not-a-uuid/repositories/" + REPOSITORY_ID + "/archive"))
        .hasStatus(HttpStatus.BAD_REQUEST);
    verifyNoInteractions(service);
  }

  @Test
  void answers400ForAnUnsafeRef() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, "../x"))
        .thenThrow(new InvalidRequestException("The ref is not valid"));

    assertThat(get(BASE + "?ref=../x")).hasStatus(HttpStatus.BAD_REQUEST);
  }

  @Test
  void answers404ForAProjectTheCallerDoesNotOwn() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, null))
        .thenThrow(new ProjectNotFoundException());

    assertThat(get(BASE)).hasStatus(HttpStatus.NOT_FOUND);
  }

  @Test
  void answers404ForARepositoryNotLinkedToTheProject() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, null))
        .thenThrow(new RepositoryNotFoundException(REPOSITORY_ID));

    assertThat(get(BASE)).hasStatus(HttpStatus.NOT_FOUND);
  }

  @Test
  void answers404ForARefThatDoesNotExist() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, "nope"))
        .thenThrow(new RefNotFoundException());

    assertThat(get(BASE + "?ref=nope"))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Ref not found");
  }

  @Test
  void answers409WhenThereIsNoCredential() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, null))
        .thenThrow(new RepositoryCredentialUnavailableException());

    assertThat(get(BASE)).hasStatus(HttpStatus.CONFLICT);
  }

  @Test
  void answers413ForAnArchiveOverTheLimit() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, null))
        .thenThrow(new ArchiveTooLargeException(1024L));

    assertThat(get(BASE)).hasStatus(HttpStatus.PAYLOAD_TOO_LARGE);
  }

  @Test
  void answers502WhenTheProviderFails() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, null))
        .thenThrow(new ProviderCommunicationException("down", null));

    assertThat(get(BASE)).hasStatus(HttpStatus.BAD_GATEWAY);
  }

  @Test
  void answers503WhenOwnershipCannotBeChecked() {
    when(service.open(PROJECT_ID, REPOSITORY_ID, OWNER_ID, null))
        .thenThrow(new ProjectServiceUnavailableException("down", null));

    assertThat(get(BASE)).hasStatus(HttpStatus.SERVICE_UNAVAILABLE);
  }

  @Test
  void isNotReachableUnderTheApiPathTheGatewayForwards() {
    String publicPath =
        "/api/v1/projects/" + PROJECT_ID + "/repositories/" + REPOSITORY_ID + "/archive";

    assertThat(get(publicPath)).hasStatus(HttpStatus.NOT_FOUND);
    verifyNoInteractions(service);
  }

  @Test
  void refusesARequestWithoutTheSecret() {
    assertThat(mvc.get().uri(BASE).header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.UNAUTHORIZED);
    verifyNoInteractions(service);
  }

  @Test
  void refusesAWrongSecret() {
    assertThat(
            mvc.get()
                .uri(BASE)
                .header("X-User-Id", OWNER_ID.toString())
                .header("X-Internal-Secret", "test-secre"))
        .hasStatus(HttpStatus.UNAUTHORIZED);
    verifyNoInteractions(service);
  }
}
