package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.projectservice.repositoryfiles.dto.RepositoryFileContentResponse;
import com.garage.projectservice.repositoryfiles.dto.RepositoryFileListResponse;
import com.garage.projectservice.repositoryfiles.service.RepositoryFilesService;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.ProviderCommunicationException;
import com.garage.projectservice.shared.exceptions.RepositoryCredentialUnavailableException;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(
    value = InternalRepositoryFilesController.class,
    properties = "garage.internal.secret=test-secret")
class InternalRepositoryFilesControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID REPOSITORY_ID = UUID.fromString("33333333-3333-3333-3333-333333333333");
  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final String BASE =
      "/internal/v1/projects/" + PROJECT_ID + "/repositories/" + REPOSITORY_ID + "/files";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private RepositoryFilesService service;

  private MockMvcTester.MockMvcRequestBuilder get(String uri) {
    return mvc.get()
        .uri(uri)
        .header("X-User-Id", OWNER_ID.toString())
        .header("X-Internal-Secret", "test-secret");
  }

  @Test
  void listsFiles() {
    when(service.list(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .thenReturn(
            new RepositoryFileListResponse(
                "main",
                false,
                List.of(new RepositoryFileListResponse.FileEntry("src/app.py", 12))));

    assertThat(get(BASE))
        .hasStatus(HttpStatus.OK)
        .bodyJson()
        .extractingPath("$.files[0].path")
        .isEqualTo("src/app.py");
  }

  @Test
  void readsFilesNamedByRepeatedPathParameters() {
    when(service.read(eq(PROJECT_ID), eq(REPOSITORY_ID), eq(OWNER_ID), any()))
        .thenReturn(
            new RepositoryFileContentResponse(
                List.of(new RepositoryFileContentResponse.FileContent("a.py", "print()")),
                List.of(new RepositoryFileContentResponse.SkippedFile("b.py", "binary"))));

    assertThat(get(BASE + "/content?path=a.py&path=b.py"))
        .hasStatus(HttpStatus.OK)
        .bodyJson()
        .extractingPath("$.skipped[0].reason")
        .isEqualTo("binary");
    verify(service).read(PROJECT_ID, REPOSITORY_ID, OWNER_ID, List.of("a.py", "b.py"));
  }

  @Test
  void keepsAPathThatContainsACommaInOnePiece() {
    when(service.read(eq(PROJECT_ID), eq(REPOSITORY_ID), eq(OWNER_ID), any()))
        .thenReturn(new RepositoryFileContentResponse(List.of(), List.of()));

    assertThat(get(BASE + "/content?path=docs/a,b.md")).hasStatus(HttpStatus.OK);
    verify(service).read(PROJECT_ID, REPOSITORY_ID, OWNER_ID, List.of("docs/a,b.md"));
  }

  @Test
  void requiresTheIdentityHeader() {
    assertThat(mvc.get().uri(BASE).header("X-Internal-Secret", "test-secret"))
        .hasStatus(HttpStatus.BAD_REQUEST);
  }

  @Test
  void answers404ForAProjectTheCallerDoesNotOwn() {
    when(service.list(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .thenThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(get(BASE)).hasStatus(HttpStatus.NOT_FOUND);
  }

  @Test
  void answers409WhenThereIsNoCredential() {
    when(service.list(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .thenThrow(new RepositoryCredentialUnavailableException());

    assertThat(get(BASE)).hasStatus(HttpStatus.CONFLICT);
  }

  @Test
  void tellsTheCallerToReconnectWhenTheProviderRejectedTheCredential() {
    when(service.list(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .thenThrow(
            new RepositoryCredentialUnavailableException(
                "The hosting provider rejected the stored credential; reconnect the repository"));

    assertThat(get(BASE)).hasStatus(HttpStatus.CONFLICT).bodyText().contains("reconnect");
  }

  @Test
  void answers502WhenTheProviderFails() {
    when(service.list(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .thenThrow(new ProviderCommunicationException("down", null));

    assertThat(get(BASE)).hasStatus(HttpStatus.BAD_GATEWAY);
  }

  @Test
  void answers400ForABadPathOrTooManyPaths() {
    when(service.read(eq(PROJECT_ID), eq(REPOSITORY_ID), eq(OWNER_ID), any()))
        .thenThrow(new InvalidRequestException("The file path is not valid"));

    assertThat(get(BASE + "/content?path=../x")).hasStatus(HttpStatus.BAD_REQUEST);
  }

  @Test
  void isNotReachableUnderTheApiPathTheGatewayForwards() {
    String publicPath =
        "/api/v1/projects/" + PROJECT_ID + "/repositories/" + REPOSITORY_ID + "/files";

    assertThat(get(publicPath)).hasStatus(HttpStatus.NOT_FOUND);
  }

  // --- the shared secret ---

  @Test
  void refusesARequestWithoutTheSecret() {
    assertThat(mvc.get().uri(BASE).header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.UNAUTHORIZED);
    assertThat(mvc.get().uri(BASE + "/content?path=a.py").header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.UNAUTHORIZED);
    verifyNoInteractions(service);
  }

  @Test
  void refusesAWrongSecretIncludingOneThatOnlyStartsRight() {
    for (String wrong :
        new String[] {"nope", "test-secre", "test-secret-and-more", "TEST-SECRET", ""}) {
      assertThat(
              mvc.get()
                  .uri(BASE)
                  .header("X-User-Id", OWNER_ID.toString())
                  .header("X-Internal-Secret", wrong))
          .as(wrong)
          .hasStatus(HttpStatus.UNAUTHORIZED);
    }
    verifyNoInteractions(service);
  }

  @Test
  void refusalNeverEchoesTheSecret() {
    assertThat(
            mvc.get()
                .uri(BASE)
                .header("X-User-Id", OWNER_ID.toString())
                .header("X-Internal-Secret", "wrong-guess"))
        .bodyText()
        .doesNotContain("wrong-guess")
        .doesNotContain("test-secret");
  }
}
