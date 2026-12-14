package com.garage.repositoryintegrationservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse;
import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse.LinkedRepository;
import com.garage.repositoryintegrationservice.listrepositories.service.ListRepositoriesService;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(
    value = InternalProjectRepositoriesController.class,
    properties = "garage.internal.secret=test-secret")
class InternalProjectRepositoriesControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID REPOSITORY_ID = UUID.fromString("33333333-3333-3333-3333-333333333333");
  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final String PATH = "/internal/v1/projects/" + PROJECT_ID + "/repositories";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private ListRepositoriesService service;

  private MockMvcTester.MockMvcRequestBuilder get() {
    return mvc.get()
        .uri(PATH)
        .header("X-User-Id", OWNER_ID.toString())
        .header("X-Internal-Secret", "test-secret");
  }

  @Test
  void listsTheLinkedRepositoriesInTheShapeTheDiagnosisServiceReads() {
    when(service.list(PROJECT_ID, OWNER_ID))
        .thenReturn(
            new LinkedRepositoriesResponse(
                List.of(
                    new LinkedRepository(
                        REPOSITORY_ID,
                        "app",
                        "https://github.com/team/app",
                        "github",
                        "develop"))));

    assertThat(get())
        .hasStatusOk()
        .bodyJson()
        .isLenientlyEqualTo(
            """
            {"repositories": [{
              "id": "33333333-3333-3333-3333-333333333333",
              "name": "app",
              "repositoryUrl": "https://github.com/team/app",
              "provider": "github",
              "defaultBranch": "develop"
            }]}
            """);
  }

  @Test
  void answers404ForAProjectTheCallerDoesNotOwn() {
    when(service.list(PROJECT_ID, OWNER_ID)).thenThrow(new ProjectNotFoundException());

    assertThat(get()).hasStatus(HttpStatus.NOT_FOUND);
  }

  @Test
  void answers503WhenOwnershipCannotBeChecked() {
    when(service.list(PROJECT_ID, OWNER_ID))
        .thenThrow(new ProjectServiceUnavailableException("down", null));

    assertThat(get()).hasStatus(HttpStatus.SERVICE_UNAVAILABLE);
  }

  @Test
  void requiresTheSecretAndTheIdentityHeader() {
    assertThat(mvc.get().uri(PATH).header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.UNAUTHORIZED);
    assertThat(mvc.get().uri(PATH).header("X-Internal-Secret", "test-secret"))
        .hasStatus(HttpStatus.BAD_REQUEST);
    verifyNoInteractions(service);
  }
}
