package com.garage.repositoryintegrationservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.when;

import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse;
import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse.LinkedRepository;
import com.garage.repositoryintegrationservice.listrepositories.service.ListRepositoriesService;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(ProjectRepositoriesController.class)
class ProjectRepositoriesControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID REPOSITORY_ID = UUID.fromString("33333333-3333-3333-3333-333333333333");
  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final String PATH = "/api/v1/projects/{projectId}/integrations/repositories";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private ListRepositoriesService service;

  @Test
  void listsTheLinkedRepositoriesForTheBrowser() {
    when(service.list(PROJECT_ID, OWNER_ID))
        .thenReturn(
            new LinkedRepositoriesResponse(
                List.of(
                    new LinkedRepository(
                        REPOSITORY_ID,
                        "project1",
                        "https://github.com/example/project1",
                        "github",
                        "master"))));

    assertThat(mvc.get().uri(PATH, PROJECT_ID).header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .isLenientlyEqualTo(
            """
            {"repositories": [{
              "id": "33333333-3333-3333-3333-333333333333",
              "name": "project1",
              "repositoryUrl": "https://github.com/example/project1",
              "provider": "github",
              "defaultBranch": "master"
            }]}
            """);
  }

  // No X-Internal-Secret: this path is public through the gateway, unlike /internal.
  @Test
  void needsNoInternalSecret() {
    when(service.list(PROJECT_ID, OWNER_ID)).thenReturn(new LinkedRepositoriesResponse(List.of()));

    assertThat(mvc.get().uri(PATH, PROJECT_ID).header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk();
  }

  @Test
  void hidesProjectsTheUserDoesNotOwn() {
    when(service.list(PROJECT_ID, OWNER_ID)).thenThrow(new ProjectNotFoundException());

    assertThat(mvc.get().uri(PATH, PROJECT_ID).header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND);
  }

  @Test
  void requiresTheUserHeaderTheGatewaySets() {
    assertThat(mvc.get().uri(PATH, PROJECT_ID)).hasStatus(HttpStatus.BAD_REQUEST);
  }
}
