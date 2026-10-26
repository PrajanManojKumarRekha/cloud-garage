package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.api.dto.PageResponse;
import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.api.dto.ProjectDetailsResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.createproject.dto.CreateProjectRequest;
import com.garage.projectservice.createproject.service.CreateProjectService;
import com.garage.projectservice.deleteproject.service.DeleteProjectService;
import com.garage.projectservice.getproject.service.GetProjectService;
import com.garage.projectservice.getprojectcontext.service.GetProjectContextService;
import com.garage.projectservice.getprojectdetails.service.GetProjectDetailsService;
import com.garage.projectservice.listprojects.service.ListProjectsService;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.updateproject.dto.UpdateProjectRequest;
import com.garage.projectservice.updateproject.service.UpdateProjectService;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@ExtendWith(OutputCaptureExtension.class)
@WebMvcTest(ProjectController.class)
class ProjectControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");

  @Autowired private MockMvcTester mvc;

  @MockitoBean private CreateProjectService createProjectService;

  @MockitoBean private GetProjectService getProjectService;

  @MockitoBean private GetProjectContextService getProjectContextService;

  @MockitoBean private GetProjectDetailsService getProjectDetailsService;

  @MockitoBean private ListProjectsService listProjectsService;

  @MockitoBean private UpdateProjectService updateProjectService;

  @MockitoBean private DeleteProjectService deleteProjectService;

  @Test
  void createsProject() {
    given(createProjectService.create(any(), any()))
        .willReturn(response("Cloud Garage", "Description", "microservices"));

    assertThat(
            mvc.post()
                .uri("/api/1/projects")
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {
                      "name": " Cloud Garage ",
                      "description": " Description ",
                      "architectureType": " MICROSERVICES "
                    }
                    """))
        .hasStatus(HttpStatus.CREATED)
        .hasContentTypeCompatibleWith(MediaType.APPLICATION_JSON)
        .bodyJson()
        .extractingPath("$.architectureType")
        .isEqualTo("microservices");

    ArgumentCaptor<CreateProjectRequest> requestCaptor =
        ArgumentCaptor.forClass(CreateProjectRequest.class);
    verify(createProjectService)
        .create(org.mockito.ArgumentMatchers.eq(OWNER_ID), requestCaptor.capture());
    assertThat(requestCaptor.getValue().name()).isEqualTo("Cloud Garage");
    assertThat(requestCaptor.getValue().architectureType()).isEqualTo("microservices");
  }

  @Test
  void rejectsAndLogsMissingOwnerHeader(CapturedOutput output) {
    assertMissingOwnerHeader(
        mvc.post()
            .uri("/api/1/projects")
            .contentType(MediaType.APPLICATION_JSON)
            .content(validCreateJson()));
    assertThat(output.getAll()).contains("Required request header is missing: X-User-Id");
    verify(createProjectService, never()).create(any(), any());
  }

  @Test
  void rejectsMalformedOwnerHeader() {
    assertInvalidHttpInput(
        mvc.post()
            .uri("/api/1/projects")
            .header("X-User-Id", "not-a-uuid")
            .contentType(MediaType.APPLICATION_JSON)
            .content(validCreateJson()));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/{projectId}/context", PROJECT_ID)
            .header("X-User-Id", "not-a-uuid"));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/{projectId}/details", PROJECT_ID)
            .header("X-User-Id", "not-a-uuid"));
    verify(createProjectService, never()).create(any(), any());
    verify(getProjectContextService, never()).get(any(), any());
    verify(getProjectDetailsService, never()).get(any(), any());
  }

  @Test
  void requiresOwnerHeaderForOwnedProjectOperations() {
    assertMissingOwnerHeader(mvc.get().uri("/api/1/projects/{projectId}", PROJECT_ID));
    assertMissingOwnerHeader(mvc.get().uri("/api/1/projects/{projectId}/context", PROJECT_ID));
    assertMissingOwnerHeader(mvc.get().uri("/api/1/projects/{projectId}/details", PROJECT_ID));
    verify(getProjectDetailsService, never()).get(any(), any());
    assertMissingOwnerHeader(mvc.get().uri("/api/1/projects"));
    assertMissingOwnerHeader(
        mvc.patch()
            .uri("/api/1/projects/{projectId}", PROJECT_ID)
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Renamed\"}"));
    assertMissingOwnerHeader(mvc.delete().uri("/api/1/projects/{projectId}", PROJECT_ID));
  }

  @Test
  void rejectsInvalidCreateRequest() {
    assertThat(
            mvc.post()
                .uri("/api/1/projects")
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {
                      "name": " ",
                      "description": null,
                      "architectureType": "distributed"
                    }
                    """))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.title").isEqualTo("Validation failed");
              assertThat(body).hasPath("$.errors.name");
              assertThat(body).hasPath("$.errors.description");
              assertThat(body).hasPath("$.errors.architectureType");
            });
    String oversizedName = "x".repeat(81);
    assertThat(
            mvc.post()
                .uri("/api/1/projects")
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(validCreateJson().replace("Garage", oversizedName)))
        .hasStatus(HttpStatus.BAD_REQUEST);
    verify(createProjectService, never()).create(any(), any());
  }

  @Test
  void rejectsMalformedAndUnknownCreateJson() {
    assertBadRequest(
        mvc.post()
            .uri("/api/1/projects")
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content("{"));
    assertBadRequest(
        mvc.post()
            .uri("/api/1/projects")
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content(
                """
                {
                  "name": "Garage",
                  "description": "Description",
                  "architectureType": "monolith",
                  "unexpected": true
                }
                """));
  }

  @Test
  void getsProject() {
    given(getProjectService.get(PROJECT_ID, OWNER_ID))
        .willReturn(response("Cloud Garage", "Description", "monolith"));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .convertTo(ProjectResponse.class)
        .satisfies(
            body -> {
              assertThat(body.id()).isEqualTo(PROJECT_ID);
              assertThat(body.name()).isEqualTo("Cloud Garage");
            });
    verify(getProjectService).get(PROJECT_ID, OWNER_ID);
  }

  @Test
  void getsProjectContext() {
    given(getProjectContextService.get(PROJECT_ID, OWNER_ID))
        .willReturn(
            new ProjectContextResponse(
                response("Cloud Garage", "Description", "monolith"),
                List.of(),
                List.of(),
                List.of(),
                List.of(),
                List.of(),
                List.of()));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}/context", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.project.id").isEqualTo(PROJECT_ID.toString());
              assertThat(body).extractingPath("$.project.name").isEqualTo("Cloud Garage");
              assertThat(body).extractingPath("$.project.description").isEqualTo("Description");
              assertThat(body).extractingPath("$.project.architectureType").isEqualTo("monolith");
              assertThat(body).extractingPath("$.repositories").isEqualTo(List.of());
              assertThat(body).extractingPath("$.components").isEqualTo(List.of());
              assertThat(body).extractingPath("$.relationships").isEqualTo(List.of());
              assertThat(body).extractingPath("$.environments").isEqualTo(List.of());
              assertThat(body).extractingPath("$.integrations").isEqualTo(List.of());
              assertThat(body).extractingPath("$.databaseMetadata").isEqualTo(List.of());
            });
    verify(getProjectContextService).get(PROJECT_ID, OWNER_ID);
  }

  @Test
  void getsProjectDetails() {
    given(getProjectDetailsService.get(PROJECT_ID, OWNER_ID))
        .willReturn(
            new ProjectDetailsResponse(
                response("Cloud Garage", "Description", "monolith"),
                List.of(),
                List.of(),
                List.of()));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}/details", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.project.id").isEqualTo(PROJECT_ID.toString());
              assertThat(body).extractingPath("$.project.name").isEqualTo("Cloud Garage");
              assertThat(body).extractingPath("$.project.description").isEqualTo("Description");
              assertThat(body).extractingPath("$.project.architectureType").isEqualTo("monolith");
              assertThat(body).extractingPath("$.components").isEqualTo(List.of());
              assertThat(body).extractingPath("$.relationships").isEqualTo(List.of());
              assertThat(body).extractingPath("$.databaseMetadata").isEqualTo(List.of());
              assertThat(body).doesNotHavePath("$.repositories");
              assertThat(body).doesNotHavePath("$.environments");
              assertThat(body).doesNotHavePath("$.integrations");
            });
    verify(getProjectDetailsService).get(PROJECT_ID, OWNER_ID);
  }

  @Test
  void returnsProblemDetailWhenProjectIsNotFound() {
    given(getProjectService.get(PROJECT_ID, OWNER_ID))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.type").isEqualTo("about:blank");
              assertThat(body).extractingPath("$.title").isEqualTo("Project not found");
              assertThat(body)
                  .extractingPath("$.detail")
                  .isEqualTo("Project " + PROJECT_ID + " was not found");
            });
  }

  @Test
  void returnsProblemDetailWhenProjectContextIsNotFound() {
    given(getProjectContextService.get(PROJECT_ID, OWNER_ID))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}/context", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.type").isEqualTo("about:blank");
              assertThat(body).extractingPath("$.title").isEqualTo("Project not found");
              assertThat(body)
                  .extractingPath("$.detail")
                  .isEqualTo("Project " + PROJECT_ID + " was not found");
            });
    verify(getProjectContextService).get(PROJECT_ID, OWNER_ID);
  }

  @Test
  void returnsProblemDetailWhenProjectDetailsIsNotFound() {
    given(getProjectDetailsService.get(PROJECT_ID, OWNER_ID))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}/details", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.detail")
        .isEqualTo("Project " + PROJECT_ID + " was not found");
    verify(getProjectDetailsService).get(PROJECT_ID, OWNER_ID);
  }

  @Test
  void rejectsMalformedProjectId() {
    assertInvalidHttpInput(
        mvc.get().uri("/api/1/projects/not-a-uuid").header("X-User-Id", OWNER_ID.toString()));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/not-a-uuid/context")
            .header("X-User-Id", OWNER_ID.toString()));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/not-a-uuid/details")
            .header("X-User-Id", OWNER_ID.toString()));
    verify(getProjectService, never()).get(any(), any());
    verify(getProjectContextService, never()).get(any(), any());
    verify(getProjectDetailsService, never()).get(any(), any());
  }

  @Test
  void listsProjectsWithDefaultsAndExplicitParameters() {
    PageResponse<ProjectResponse> page =
        new PageResponse<>(
            List.of(response("Garage", "Description", "monolith")), 0, 20, 1, 1, true);
    given(listProjectsService.list(OWNER_ID, 0, 20, "id,asc")).willReturn(page);
    given(listProjectsService.list(OWNER_ID, 1, 5, "name,desc"))
        .willReturn(new PageResponse<>(List.of(), 1, 5, 6, 2, true));

    assertThat(mvc.get().uri("/api/1/projects").header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.totalElements")
        .isEqualTo(1);
    assertThat(
            mvc.get()
                .uri("/api/1/projects?page=1&size=5&sort=name,desc")
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk();

    verify(listProjectsService).list(OWNER_ID, 0, 20, "id,asc");
    verify(listProjectsService).list(OWNER_ID, 1, 5, "name,desc");
  }

  @Test
  void mapsInvalidListRequestToProblemDetail() {
    given(listProjectsService.list(OWNER_ID, 0, 0, "id,asc"))
        .willThrow(new InvalidRequestException("size must be between 1 and 100"));

    assertThat(mvc.get().uri("/api/1/projects?size=0").header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.title").isEqualTo("Invalid request");
              assertThat(body)
                  .extractingPath("$.detail")
                  .isEqualTo("size must be between 1 and 100");
            });
  }

  @Test
  void patchesProjectAndPreservesPresenceInformation() {
    given(
            updateProjectService.update(
                org.mockito.ArgumentMatchers.eq(PROJECT_ID),
                org.mockito.ArgumentMatchers.eq(OWNER_ID),
                any()))
        .willReturn(response("Renamed", "Description", "monolith"));

    assertThat(
            mvc.patch()
                .uri("/api/1/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"name\":\"Renamed\"}"))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.name")
        .isEqualTo("Renamed");

    ArgumentCaptor<UpdateProjectRequest> requestCaptor =
        ArgumentCaptor.forClass(UpdateProjectRequest.class);
    verify(updateProjectService)
        .update(
            org.mockito.ArgumentMatchers.eq(PROJECT_ID),
            org.mockito.ArgumentMatchers.eq(OWNER_ID),
            requestCaptor.capture());
    assertThat(requestCaptor.getValue().isNamePresent()).isTrue();
    assertThat(requestCaptor.getValue().isDescriptionPresent()).isFalse();
  }

  @Test
  void rejectsInvalidPatchBodies() {
    assertValidationFailure("{}");
    assertValidationFailure("{\"name\":null}");
    assertValidationFailure("{\"name\":\" \"}");
    assertValidationFailure("{\"architectureType\":\"MONOLITH\"}");
    assertValidationFailure("{\"name\":\"" + "x".repeat(81) + "\"}");
    assertBadRequest(
        mvc.patch()
            .uri("/api/1/projects/{projectId}", PROJECT_ID)
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content("{"));
    assertBadRequest(
        mvc.patch()
            .uri("/api/1/projects/{projectId}", PROJECT_ID)
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Renamed\",\"unexpected\":true}"));
    verify(updateProjectService, never()).update(any(), any(), any());
  }

  @Test
  void mapsPatchNotFoundAndMalformedId() {
    given(
            updateProjectService.update(
                org.mockito.ArgumentMatchers.eq(PROJECT_ID),
                org.mockito.ArgumentMatchers.eq(OWNER_ID),
                any()))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(
            mvc.patch()
                .uri("/api/1/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"name\":\"Renamed\"}"))
        .hasStatus(HttpStatus.NOT_FOUND);
    assertInvalidHttpInput(
        mvc.patch()
            .uri("/api/1/projects/not-a-uuid")
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Renamed\"}"));
  }

  @Test
  void deletesProject() {
    assertThat(
            mvc.delete()
                .uri("/api/1/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NO_CONTENT)
        .hasBodyTextEqualTo("");
    verify(deleteProjectService).delete(PROJECT_ID, OWNER_ID);
  }

  @Test
  void mapsDeleteNotFoundAndMalformedId() {
    org.mockito.BDDMockito.willThrow(new ProjectNotFoundException(PROJECT_ID))
        .given(deleteProjectService)
        .delete(PROJECT_ID, OWNER_ID);

    assertThat(
            mvc.delete()
                .uri("/api/1/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND);
    assertInvalidHttpInput(
        mvc.delete().uri("/api/1/projects/not-a-uuid").header("X-User-Id", OWNER_ID.toString()));
  }

  @Test
  void mapsUnexpectedFailuresAndRejectsUnsupportedApiVersion() {
    given(getProjectService.get(PROJECT_ID, OWNER_ID))
        .willThrow(new IllegalStateException("failure"));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus5xxServerError()
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Internal server error");
    assertThat(
            mvc.get()
                .uri("/api/2/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus4xxClientError();
    assertThat(
            mvc.get()
                .uri("/api/2/projects/{projectId}/context", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus4xxClientError();
    assertThat(
            mvc.get()
                .uri("/api/2/projects/{projectId}/details", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus4xxClientError();
  }

  private static ProjectResponse response(
      String name, String description, String architectureType) {
    return new ProjectResponse(PROJECT_ID, name, description, architectureType);
  }

  private static String validCreateJson() {
    return """
        {
          "name": "Garage",
          "description": "Description",
          "architectureType": "monolith"
        }
        """;
  }

  private void assertValidationFailure(String content) {
    assertThat(
            mvc.patch()
                .uri("/api/1/projects/{projectId}", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(content))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Validation failed");
  }

  private static void assertBadRequest(MockMvcTester.MockMvcRequestBuilder request) {
    assertThat(request)
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.detail")
        .isEqualTo("Request body is not valid JSON");
  }

  private static void assertInvalidHttpInput(MockMvcTester.MockMvcRequestBuilder request) {
    assertThat(request)
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.detail")
        .isEqualTo("The request could not be processed");
  }

  private static void assertMissingOwnerHeader(MockMvcTester.MockMvcRequestBuilder request) {
    assertThat(request)
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.detail")
        .isEqualTo("Required request header 'X-User-Id' is missing");
  }
}
