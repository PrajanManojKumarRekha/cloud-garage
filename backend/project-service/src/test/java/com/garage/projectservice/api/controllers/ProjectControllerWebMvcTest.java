package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.api.dto.PageResponse;
import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.api.dto.ProjectDetailsResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.api.dto.RepositoryResponse;
import com.garage.projectservice.createcomponent.dto.CreateProjectComponentRequest;
import com.garage.projectservice.createcomponent.service.CreateProjectComponentService;
import com.garage.projectservice.createdatabasetable.dto.CreateDatabaseTableRequest;
import com.garage.projectservice.createdatabasetable.service.CreateDatabaseTableService;
import com.garage.projectservice.createproject.dto.CreateProjectRequest;
import com.garage.projectservice.createproject.service.CreateProjectService;
import com.garage.projectservice.createrepository.dto.CreateRepositoryRequest;
import com.garage.projectservice.createrepository.service.CreateProjectRepositoryService;
import com.garage.projectservice.deletedatabasetable.service.DeleteDatabaseTableService;
import com.garage.projectservice.deleteproject.service.DeleteProjectService;
import com.garage.projectservice.deleteprojectcomponent.service.DeleteProjectComponentService;
import com.garage.projectservice.deleterepository.service.DeleteProjectRepositoryService;
import com.garage.projectservice.getdatabasetable.service.GetDatabaseTableService;
import com.garage.projectservice.getproject.service.GetProjectService;
import com.garage.projectservice.getprojectcomponent.service.GetProjectComponentService;
import com.garage.projectservice.getprojectcontext.service.GetProjectContextService;
import com.garage.projectservice.getprojectdetails.service.GetProjectDetailsService;
import com.garage.projectservice.getprojectrepository.service.GetProjectRepositoryService;
import com.garage.projectservice.listdatabasetables.service.ListDatabaseTablesService;
import com.garage.projectservice.listprojectcomponents.service.ListProjectComponentsService;
import com.garage.projectservice.listprojectrepositories.service.ListProjectRepositoriesService;
import com.garage.projectservice.listprojects.service.ListProjectsService;
import com.garage.projectservice.shared.exceptions.ComponentInUseException;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.DatabaseTableNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryInUseException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import com.garage.projectservice.updatedatabasetable.dto.UpdateDatabaseTableRequest;
import com.garage.projectservice.updatedatabasetable.service.UpdateDatabaseTableService;
import com.garage.projectservice.updateproject.dto.UpdateProjectRequest;
import com.garage.projectservice.updateproject.service.UpdateProjectService;
import com.garage.projectservice.updateprojectcomponent.dto.UpdateProjectComponentRequest;
import com.garage.projectservice.updateprojectcomponent.service.UpdateProjectComponentService;
import com.garage.projectservice.updaterepository.dto.UpdateRepositoryRequest;
import com.garage.projectservice.updaterepository.service.UpdateProjectRepositoryService;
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

  @MockitoBean private CreateProjectRepositoryService createProjectRepositoryService;

  @MockitoBean private CreateProjectComponentService createProjectComponentService;

  @MockitoBean private CreateDatabaseTableService createDatabaseTableService;

  @MockitoBean private ListDatabaseTablesService listDatabaseTablesService;

  @MockitoBean private GetDatabaseTableService getDatabaseTableService;

  @MockitoBean private ListProjectComponentsService listProjectComponentsService;

  @MockitoBean private GetProjectComponentService getProjectComponentService;

  @MockitoBean private GetProjectService getProjectService;

  @MockitoBean private ListProjectRepositoriesService listProjectRepositoriesService;

  @MockitoBean private GetProjectRepositoryService getProjectRepositoryService;

  @MockitoBean private GetProjectContextService getProjectContextService;

  @MockitoBean private GetProjectDetailsService getProjectDetailsService;

  @MockitoBean private ListProjectsService listProjectsService;

  @MockitoBean private UpdateProjectService updateProjectService;

  @MockitoBean private UpdateProjectComponentService updateProjectComponentService;

  @MockitoBean private UpdateDatabaseTableService updateDatabaseTableService;

  @MockitoBean private UpdateProjectRepositoryService updateProjectRepositoryService;

  @MockitoBean private DeleteProjectService deleteProjectService;

  @MockitoBean private DeleteDatabaseTableService deleteDatabaseTableService;

  @MockitoBean private DeleteProjectComponentService deleteProjectComponentService;

  @MockitoBean private DeleteProjectRepositoryService deleteProjectRepositoryService;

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
  void createsRepository() {
    given(createProjectRepositoryService.create(any(), any(), any()))
        .willReturn(
            new RepositoryResponse(
                UUID.fromString("33333333-3333-3333-3333-333333333333"),
                "API",
                "https://github.com/garage/api",
                "github",
                "main"));

    assertThat(
            mvc.post()
                .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {
                      "name": " API ",
                      "repositoryUrl": " https://github.com/garage/api ",
                      "provider": " GITHUB ",
                      "defaultBranch": " main "
                    }
                    """))
        .hasStatus(HttpStatus.CREATED)
        .hasContentTypeCompatibleWith(MediaType.APPLICATION_JSON)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.id").isNotNull();
              assertThat(body).extractingPath("$.name").isEqualTo("API");
              assertThat(body)
                  .extractingPath("$.repositoryUrl")
                  .isEqualTo("https://github.com/garage/api");
              assertThat(body).extractingPath("$.provider").isEqualTo("github");
              assertThat(body).extractingPath("$.defaultBranch").isEqualTo("main");
              assertThat(body).doesNotHavePath("$.accessToken");
              assertThat(body).doesNotHavePath("$.refreshToken");
            });

    ArgumentCaptor<CreateRepositoryRequest> requestCaptor =
        ArgumentCaptor.forClass(CreateRepositoryRequest.class);
    verify(createProjectRepositoryService)
        .create(
            org.mockito.ArgumentMatchers.eq(PROJECT_ID),
            org.mockito.ArgumentMatchers.eq(OWNER_ID),
            requestCaptor.capture());
    assertThat(requestCaptor.getValue().name()).isEqualTo("API");
    assertThat(requestCaptor.getValue().repositoryUrl()).isEqualTo("https://github.com/garage/api");
    assertThat(requestCaptor.getValue().provider()).isEqualTo("github");
    assertThat(requestCaptor.getValue().defaultBranch()).isEqualTo("main");
  }

  @Test
  void createsComponent() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    given(createProjectComponentService.create(any(), any(), any()))
        .willReturn(
            new ProjectComponentResponse(
                UUID.fromString("44444444-4444-4444-4444-444444444444"),
                repositoryId,
                "Orders",
                "service",
                "Order service",
                "Java",
                "/orders"));

    assertThat(
            mvc.post()
                .uri("/api/1/projects/{projectId}/components", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {
                      "repositoryId": "33333333-3333-3333-3333-333333333333",
                      "name": " Orders ",
                      "componentType": " SERVICE ",
                      "description": " Order service ",
                      "technology": " Java ",
                      "sourcePath": " /orders "
                    }
                    """))
        .hasStatus(HttpStatus.CREATED)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.id").isNotNull();
              assertThat(body).extractingPath("$.repositoryId").isEqualTo(repositoryId.toString());
              assertThat(body).extractingPath("$.name").isEqualTo("Orders");
              assertThat(body).extractingPath("$.componentType").isEqualTo("service");
            });

    ArgumentCaptor<CreateProjectComponentRequest> requestCaptor =
        ArgumentCaptor.forClass(CreateProjectComponentRequest.class);
    verify(createProjectComponentService)
        .create(eq(PROJECT_ID), eq(OWNER_ID), requestCaptor.capture());
    assertThat(requestCaptor.getValue().name()).isEqualTo("Orders");
    assertThat(requestCaptor.getValue().componentType()).isEqualTo("service");
    assertThat(requestCaptor.getValue().repositoryId()).isEqualTo(repositoryId);
  }

  @Test
  void createsDatabaseTable() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    UUID tableId = UUID.fromString("55555555-5555-5555-5555-555555555555");
    given(createDatabaseTableService.create(any(), any(), any(), any()))
        .willReturn(
            new DatabaseTableResponse(
                tableId,
                componentId,
                "Orders",
                "public",
                "Order data",
                List.of(),
                List.of(),
                List.of(),
                java.time.Instant.parse("2026-01-01T00:00:00Z"),
                java.time.Instant.parse("2026-01-01T00:00:00Z")));

    assertThat(
            mvc.post()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}/database-tables",
                    PROJECT_ID,
                    componentId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {
                      "tableName": " Orders ",
                      "schemaName": " public ",
                      "description": " Order data "
                    }
                    """))
        .hasStatus(HttpStatus.CREATED)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.id").isEqualTo(tableId.toString());
              assertThat(body)
                  .extractingPath("$.databaseComponentId")
                  .isEqualTo(componentId.toString());
              assertThat(body).extractingPath("$.tableName").isEqualTo("Orders");
              assertThat(body).extractingPath("$.schemaName").isEqualTo("public");
              assertThat(body).extractingPath("$.description").isEqualTo("Order data");
              assertThat(body).extractingPath("$.columns").isEqualTo(List.of());
              assertThat(body).extractingPath("$.foreignKeys").isEqualTo(List.of());
              assertThat(body).extractingPath("$.indexes").isEqualTo(List.of());
            });

    ArgumentCaptor<CreateDatabaseTableRequest> requestCaptor =
        ArgumentCaptor.forClass(CreateDatabaseTableRequest.class);
    verify(createDatabaseTableService)
        .create(eq(PROJECT_ID), eq(componentId), eq(OWNER_ID), requestCaptor.capture());
    assertThat(requestCaptor.getValue().tableName()).isEqualTo("Orders");
    assertThat(requestCaptor.getValue().schemaName()).isEqualTo("public");
    assertThat(requestCaptor.getValue().description()).isEqualTo("Order data");
  }

  @Test
  void listsDatabaseTables() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    given(listDatabaseTablesService.list(PROJECT_ID, componentId, OWNER_ID))
        .willReturn(
            List.of(
                new DatabaseTableResponse(
                    UUID.fromString("55555555-5555-5555-5555-555555555555"),
                    componentId,
                    "Orders",
                    "sales",
                    "Order data",
                    List.of(),
                    List.of(),
                    List.of(),
                    java.time.Instant.parse("2026-01-01T00:00:00Z"),
                    java.time.Instant.parse("2026-01-01T00:00:00Z"))));

    assertThat(
            mvc.get()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}/database-tables",
                    PROJECT_ID,
                    componentId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body)
                  .extractingPath("$[0].databaseComponentId")
                  .isEqualTo(componentId.toString());
              assertThat(body).extractingPath("$[0].tableName").isEqualTo("Orders");
              assertThat(body).extractingPath("$[0].schemaName").isEqualTo("sales");
            });

    verify(listDatabaseTablesService).list(PROJECT_ID, componentId, OWNER_ID);
  }

  @Test
  void getsDatabaseTable() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    UUID tableId = UUID.fromString("55555555-5555-5555-5555-555555555555");
    given(getDatabaseTableService.get(PROJECT_ID, componentId, tableId, OWNER_ID))
        .willReturn(
            new DatabaseTableResponse(
                tableId,
                componentId,
                "Orders",
                "sales",
                "Order data",
                List.of(),
                List.of(),
                List.of(),
                java.time.Instant.parse("2026-01-01T00:00:00Z"),
                java.time.Instant.parse("2026-01-01T00:00:00Z")));

    assertThat(
            mvc.get()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}/database-tables/{databaseTableId}",
                    PROJECT_ID,
                    componentId,
                    tableId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.id").isEqualTo(tableId.toString());
              assertThat(body)
                  .extractingPath("$.databaseComponentId")
                  .isEqualTo(componentId.toString());
              assertThat(body).extractingPath("$.tableName").isEqualTo("Orders");
            });

    verify(getDatabaseTableService).get(PROJECT_ID, componentId, tableId, OWNER_ID);
  }

  @Test
  void mapsMissingDatabaseTableToNotFound() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    UUID tableId = UUID.fromString("55555555-5555-5555-5555-555555555555");
    given(getDatabaseTableService.get(PROJECT_ID, componentId, tableId, OWNER_ID))
        .willThrow(new DatabaseTableNotFoundException(tableId));

    assertThat(
            mvc.get()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}/database-tables/{databaseTableId}",
                    PROJECT_ID,
                    componentId,
                    tableId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Database table not found");
  }

  @Test
  void patchesDatabaseTableAndReturnsUpdatedMetadata() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    UUID tableId = UUID.fromString("55555555-5555-5555-5555-555555555555");
    given(updateDatabaseTableService.update(any(), any(), any(), any(), any()))
        .willReturn(
            new DatabaseTableResponse(
                tableId,
                componentId,
                "Customers",
                "sales",
                "Customer data",
                List.of(),
                List.of(),
                List.of(),
                java.time.Instant.parse("2026-01-01T00:00:00Z"),
                java.time.Instant.parse("2026-01-02T00:00:00Z")));

    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}/database-tables/{databaseTableId}",
                    PROJECT_ID,
                    componentId,
                    tableId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {
                      "tableName": " Customers ",
                      "schemaName": " sales ",
                      "description": " Customer data "
                    }
                    """))
        .hasStatusOk()
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.id").isEqualTo(tableId.toString());
              assertThat(body)
                  .extractingPath("$.databaseComponentId")
                  .isEqualTo(componentId.toString());
              assertThat(body).extractingPath("$.tableName").isEqualTo("Customers");
              assertThat(body).extractingPath("$.schemaName").isEqualTo("sales");
              assertThat(body).extractingPath("$.description").isEqualTo("Customer data");
            });

    ArgumentCaptor<UpdateDatabaseTableRequest> requestCaptor =
        ArgumentCaptor.forClass(UpdateDatabaseTableRequest.class);
    verify(updateDatabaseTableService)
        .update(
            eq(PROJECT_ID), eq(componentId), eq(tableId), eq(OWNER_ID), requestCaptor.capture());
    assertThat(requestCaptor.getValue().getTableName()).isEqualTo("Customers");
    assertThat(requestCaptor.getValue().getSchemaName()).isEqualTo("sales");
    assertThat(requestCaptor.getValue().getDescription()).isEqualTo("Customer data");
    assertThat(requestCaptor.getValue().isTableNamePresent()).isTrue();
    assertThat(requestCaptor.getValue().isSchemaNamePresent()).isTrue();
    assertThat(requestCaptor.getValue().isDescriptionPresent()).isTrue();
  }

  @Test
  void rejectsInvalidDatabaseTablePatchRequests() {
    UUID componentId = UUID.randomUUID();
    UUID tableId = UUID.randomUUID();
    String url =
        "/api/1/projects/{projectId}/components/{componentId}/database-tables/{databaseTableId}";

    assertThat(
            mvc.patch()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{}"))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Validation failed");

    for (String content :
        List.of(
            "{\"tableName\":\" \"}",
            "{\"tableName\":\"" + "x".repeat(256) + "\"}",
            "{\"schemaName\":\"  \"}",
            "{\"schemaName\":\"" + "x".repeat(256) + "\"}",
            "{\"schemaName\":null}",
            "{\"description\":\"  \"}",
            "{\"description\":null}",
            "{\"tableName\":null}",
            "{\"databaseTableId\":\"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa\"}",
            "{\"databaseComponentId\":\"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa\"}",
            "{\"createdAt\":\"2000-01-01T00:00:00Z\"}",
            "{\"updatedAt\":\"2000-01-01T00:00:00Z\"}")) {
      assertThat(
              mvc.patch()
                  .uri(url, PROJECT_ID, componentId, tableId)
                  .header("X-User-Id", OWNER_ID.toString())
                  .contentType(MediaType.APPLICATION_JSON)
                  .content(content))
          .hasStatus(HttpStatus.BAD_REQUEST);
    }

    verify(updateDatabaseTableService, never()).update(any(), any(), any(), any(), any());
  }

  @Test
  void mapsDatabaseTablePatchErrors() {
    UUID componentId = UUID.randomUUID();
    UUID tableId = UUID.randomUUID();
    String url =
        "/api/1/projects/{projectId}/components/{componentId}/database-tables/{databaseTableId}";
    String validBody = "{\"tableName\":\"Customers\"}";

    org.mockito.BDDMockito.willThrow(new ProjectNotFoundException(PROJECT_ID))
        .given(updateDatabaseTableService)
        .update(eq(PROJECT_ID), eq(componentId), eq(tableId), eq(OWNER_ID), any());
    assertThat(
            mvc.patch()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(validBody))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Project not found");

    org.mockito.BDDMockito.willThrow(new ComponentNotFoundException(componentId))
        .given(updateDatabaseTableService)
        .update(eq(PROJECT_ID), eq(componentId), eq(tableId), eq(OWNER_ID), any());
    assertThat(
            mvc.patch()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(validBody))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Component not found");

    org.mockito.BDDMockito.willThrow(new DatabaseTableNotFoundException(tableId))
        .given(updateDatabaseTableService)
        .update(eq(PROJECT_ID), eq(componentId), eq(tableId), eq(OWNER_ID), any());
    assertThat(
            mvc.patch()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(validBody))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Database table not found");

    org.mockito.BDDMockito.willThrow(new InvalidRequestException("not a database component"))
        .given(updateDatabaseTableService)
        .update(eq(PROJECT_ID), eq(componentId), eq(tableId), eq(OWNER_ID), any());
    assertThat(
            mvc.patch()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(validBody))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Invalid request");
  }

  @Test
  void rejectsInvalidDatabaseTableRequest() {
    assertThat(
            mvc.post()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}/database-tables",
                    PROJECT_ID,
                    UUID.randomUUID())
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"tableName\":\" \",\"schemaName\":\"" + "x".repeat(256) + "\"}"))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.title").isEqualTo("Validation failed");
              assertThat(body).hasPath("$.errors.tableName");
              assertThat(body).hasPath("$.errors.schemaName");
            });
    verify(createDatabaseTableService, never()).create(any(), any(), any(), any());
  }

  @Test
  void listsComponents() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    given(listProjectComponentsService.list(PROJECT_ID, OWNER_ID))
        .willReturn(
            List.of(
                new ProjectComponentResponse(
                    componentId, null, "Orders", "service", "Description", "Java", "/orders")));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}/components", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$[0].name")
        .isEqualTo("Orders");
    verify(listProjectComponentsService).list(PROJECT_ID, OWNER_ID);
  }

  @Test
  void getsComponent() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    given(getProjectComponentService.get(PROJECT_ID, componentId, OWNER_ID))
        .willReturn(
            new ProjectComponentResponse(
                componentId, null, "Orders", "service", "Description", "Java", "/orders"));

    assertThat(
            mvc.get()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}", PROJECT_ID, componentId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.id")
        .isEqualTo(componentId.toString());
    verify(getProjectComponentService).get(PROJECT_ID, componentId, OWNER_ID);
  }

  @Test
  void patchesComponent() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    given(
            updateProjectComponentService.update(
                eq(PROJECT_ID), eq(componentId), eq(OWNER_ID), any()))
        .willReturn(
            new ProjectComponentResponse(
                componentId, null, "Orders API", "frontend", "Description", "React", "/orders"));

    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}", PROJECT_ID, componentId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {"name":" Orders API ","componentType":" FRONTEND ","technology":" React "}
                    """))
        .hasStatusOk()
        .bodyJson()
        .extractingPath("$.name")
        .isEqualTo("Orders API");

    ArgumentCaptor<UpdateProjectComponentRequest> requestCaptor =
        ArgumentCaptor.forClass(UpdateProjectComponentRequest.class);
    verify(updateProjectComponentService)
        .update(eq(PROJECT_ID), eq(componentId), eq(OWNER_ID), requestCaptor.capture());
    assertThat(requestCaptor.getValue().isNamePresent()).isTrue();
    assertThat(requestCaptor.getValue().getName()).isEqualTo("Orders API");
    assertThat(requestCaptor.getValue().isComponentTypePresent()).isTrue();
    assertThat(requestCaptor.getValue().getComponentType()).isEqualTo("frontend");
    assertThat(requestCaptor.getValue().getTechnology()).isEqualTo("React");
  }

  @Test
  void rejectsEmptyAndInvalidComponentPatchRequests() {
    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}",
                    PROJECT_ID,
                    UUID.randomUUID())
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{}"))
        .hasStatus(HttpStatus.BAD_REQUEST);
    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}",
                    PROJECT_ID,
                    UUID.randomUUID())
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"componentType\":\"distributed\"}"))
        .hasStatus(HttpStatus.BAD_REQUEST);
    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}",
                    PROJECT_ID,
                    UUID.randomUUID())
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"description\":null}"))
        .hasStatus(HttpStatus.BAD_REQUEST);
    verify(updateProjectComponentService, never()).update(any(), any(), any(), any());
  }

  @Test
  void returnsNotFoundWhenPatchProjectOrComponentDoesNotExist() {
    UUID componentId = UUID.randomUUID();
    String content = "{\"name\":\"Orders\"}";
    given(
            updateProjectComponentService.update(
                eq(PROJECT_ID), eq(componentId), eq(OWNER_ID), any()))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}", PROJECT_ID, componentId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(content))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Project not found");

    given(
            updateProjectComponentService.update(
                eq(PROJECT_ID), eq(componentId), eq(OWNER_ID), any()))
        .willThrow(new ComponentNotFoundException(componentId));
    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}", PROJECT_ID, componentId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(content))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Component not found");
  }

  @Test
  void rejectsMalformedComponentReadInputs() {
    assertMissingOwnerHeader(mvc.get().uri("/api/1/projects/{projectId}/components", PROJECT_ID));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/not-a-uuid/components")
            .header("X-User-Id", OWNER_ID.toString()));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/{projectId}/components/not-a-uuid", PROJECT_ID)
            .header("X-User-Id", OWNER_ID.toString()));
    verify(listProjectComponentsService, never()).list(any(), any());
    verify(getProjectComponentService, never()).get(any(), any(), any());
  }

  @Test
  void rejectsInvalidComponentCreateRequests() {
    assertThat(
            mvc.post()
                .uri("/api/1/projects/{projectId}/components", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {"name":" ","componentType":"invalid"}
                    """))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Validation failed");
    verify(createProjectComponentService, never()).create(any(), any(), any());
  }

  @Test
  void rejectsMalformedComponentCreateInputs() {
    assertInvalidHttpInput(
        mvc.post()
            .uri("/api/1/projects/not-a-uuid/components")
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Orders\",\"componentType\":\"service\"}"));
    assertInvalidHttpInput(
        mvc.post()
            .uri("/api/1/projects/{projectId}/components", PROJECT_ID)
            .header("X-User-Id", "not-a-uuid")
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Orders\",\"componentType\":\"service\"}"));
    verify(createProjectComponentService, never()).create(any(), any(), any());
  }

  @Test
  void listsRepositories() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    given(listProjectRepositoriesService.list(PROJECT_ID, OWNER_ID))
        .willReturn(
            List.of(
                new RepositoryResponse(
                    repositoryId, "API", "https://github.com/garage/api", "github", "main")));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$[0].id").isEqualTo(repositoryId.toString());
              assertThat(body).extractingPath("$[0].name").isEqualTo("API");
              assertThat(body)
                  .extractingPath("$[0].repositoryUrl")
                  .isEqualTo("https://github.com/garage/api");
              assertThat(body).extractingPath("$[0].provider").isEqualTo("github");
              assertThat(body).extractingPath("$[0].defaultBranch").isEqualTo("main");
              assertThat(body).doesNotHavePath("$[0].accessToken");
              assertThat(body).doesNotHavePath("$[0].refreshToken");
            });

    verify(listProjectRepositoriesService).list(PROJECT_ID, OWNER_ID);
  }

  @Test
  void getsRepositoryById() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    given(getProjectRepositoryService.get(PROJECT_ID, repositoryId, OWNER_ID))
        .willReturn(
            new RepositoryResponse(
                repositoryId, "API", "https://github.com/garage/api", "github", "main"));

    assertThat(
            mvc.get()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatusOk()
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.id").isEqualTo(repositoryId.toString());
              assertThat(body).extractingPath("$.name").isEqualTo("API");
              assertThat(body).doesNotHavePath("$.accessToken");
              assertThat(body).doesNotHavePath("$.refreshToken");
            });

    verify(getProjectRepositoryService).get(PROJECT_ID, repositoryId, OWNER_ID);
  }

  @Test
  void rejectsMalformedRepositoryReadInputs() {
    assertMissingOwnerHeader(mvc.get().uri("/api/1/projects/{projectId}/repositories", PROJECT_ID));
    assertMissingOwnerHeader(
        mvc.get()
            .uri(
                "/api/1/projects/{projectId}/repositories/{repositoryId}",
                PROJECT_ID,
                UUID.fromString("33333333-3333-3333-3333-333333333333")));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
            .header("X-User-Id", "not-a-uuid"));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/not-a-uuid/repositories")
            .header("X-User-Id", OWNER_ID.toString()));
    assertInvalidHttpInput(
        mvc.get()
            .uri("/api/1/projects/{projectId}/repositories/not-a-uuid", PROJECT_ID)
            .header("X-User-Id", OWNER_ID.toString()));
    verify(listProjectRepositoriesService, never()).list(any(), any());
    verify(getProjectRepositoryService, never()).get(any(), any(), any());
  }

  @Test
  void mapsRepositoryNotFoundErrors() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    UUID missingProjectRepositoryId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    given(listProjectRepositoriesService.list(PROJECT_ID, OWNER_ID))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));
    given(getProjectRepositoryService.get(PROJECT_ID, missingProjectRepositoryId, OWNER_ID))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(
            mvc.get()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    missingProjectRepositoryId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Project not found");

    given(getProjectRepositoryService.get(PROJECT_ID, repositoryId, OWNER_ID))
        .willThrow(new RepositoryNotFoundException(repositoryId));

    assertThat(
            mvc.get()
                .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Project not found");
    assertThat(
            mvc.get()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Repository not found");
  }

  @Test
  void defaultsRepositoryBranchWhenOmitted() {
    given(createProjectRepositoryService.create(any(), any(), any()))
        .willReturn(
            new RepositoryResponse(
                UUID.fromString("33333333-3333-3333-3333-333333333333"),
                "API",
                "https://github.com/garage/api",
                "github",
                "main"));

    assertThat(
            mvc.post()
                .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(
                    """
                    {
                      "name": "API",
                      "repositoryUrl": "https://github.com/garage/api",
                      "provider": "github"
                    }
                    """))
        .hasStatus(HttpStatus.CREATED);

    ArgumentCaptor<CreateRepositoryRequest> requestCaptor =
        ArgumentCaptor.forClass(CreateRepositoryRequest.class);
    verify(createProjectRepositoryService).create(any(), any(), requestCaptor.capture());
    assertThat(requestCaptor.getValue().defaultBranch()).isEqualTo("main");
  }

  @Test
  void rejectsInvalidRepositoryCreateRequests() {
    assertRepositoryValidationFailure(
        "{\"name\":\" \",\"repositoryUrl\":\"https://example.com\",\"provider\":\"github\"}",
        "name");
    assertRepositoryValidationFailure(
        "{\"name\":\""
            + "x".repeat(256)
            + "\",\"repositoryUrl\":\"https://example.com\",\"provider\":\"github\"}",
        "name");
    assertRepositoryValidationFailure(
        "{\"name\":\"API\",\"repositoryUrl\":\" \",\"provider\":\"github\"}", "repositoryUrl");
    assertRepositoryValidationFailure(
        "{\"name\":\"API\",\"repositoryUrl\":\"" + "x".repeat(2049) + "\",\"provider\":\"github\"}",
        "repositoryUrl");
    assertRepositoryValidationFailure(
        "{\"name\":\"API\",\"repositoryUrl\":\"https://example.com\",\"provider\":\"azure\"}",
        "provider");
    assertRepositoryValidationFailure(
        "{\"name\":\"API\",\"repositoryUrl\":\"https://example.com\",\"provider\":\"github\",\"defaultBranch\":\" \"}",
        "defaultBranch");
    assertRepositoryValidationFailure(
        "{\"name\":\"API\",\"repositoryUrl\":\"https://example.com\",\"provider\":\"github\",\"defaultBranch\":\""
            + "x".repeat(256)
            + "\"}",
        "defaultBranch");
    verify(createProjectRepositoryService, never()).create(any(), any(), any());
  }

  @Test
  void rejectsMalformedRepositoryOwnerAndProjectIds() {
    assertMissingOwnerHeader(
        mvc.post()
            .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
            .contentType(MediaType.APPLICATION_JSON)
            .content(validRepositoryCreateJson()));
    assertInvalidHttpInput(
        mvc.post()
            .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
            .header("X-User-Id", "not-a-uuid")
            .contentType(MediaType.APPLICATION_JSON)
            .content(validRepositoryCreateJson()));
    assertInvalidHttpInput(
        mvc.post()
            .uri("/api/1/projects/not-a-uuid/repositories")
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content(validRepositoryCreateJson()));
    verify(createProjectRepositoryService, never()).create(any(), any(), any());
  }

  @Test
  void mapsRepositoryProjectNotFound() {
    given(createProjectRepositoryService.create(eq(PROJECT_ID), eq(OWNER_ID), any()))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(
            mvc.post()
                .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(validRepositoryCreateJson()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.detail")
        .isEqualTo("Project " + PROJECT_ID + " was not found");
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
  void patchesRepositoryAndPreservesProvider() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    given(
            updateProjectRepositoryService.update(
                eq(PROJECT_ID), eq(repositoryId), eq(OWNER_ID), any()))
        .willReturn(
            new RepositoryResponse(
                repositoryId, "Renamed API", "https://github.com/garage/api", "github", "main"));

    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"name\":\" Renamed API \"}"))
        .hasStatusOk()
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.name").isEqualTo("Renamed API");
              assertThat(body).extractingPath("$.provider").isEqualTo("github");
              assertThat(body).doesNotHavePath("$.accessToken");
              assertThat(body).doesNotHavePath("$.refreshToken");
            });

    ArgumentCaptor<UpdateRepositoryRequest> requestCaptor =
        ArgumentCaptor.forClass(UpdateRepositoryRequest.class);
    verify(updateProjectRepositoryService)
        .update(eq(PROJECT_ID), eq(repositoryId), eq(OWNER_ID), requestCaptor.capture());
    assertThat(requestCaptor.getValue().isNamePresent()).isTrue();
    assertThat(requestCaptor.getValue().getName()).isEqualTo("Renamed API");
    assertThat(requestCaptor.getValue().isRepositoryUrlPresent()).isFalse();
    assertThat(requestCaptor.getValue().isDefaultBranchPresent()).isFalse();
  }

  @Test
  void rejectsInvalidRepositoryPatchBodies() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    assertRepositoryPatchValidationFailure(repositoryId, "{}");
    assertRepositoryPatchValidationFailure(repositoryId, "{\"name\":null}");
    assertRepositoryPatchValidationFailure(repositoryId, "{\"name\":\" \"}");
    assertRepositoryPatchValidationFailure(repositoryId, "{\"name\":\"" + "x".repeat(256) + "\"}");
    assertRepositoryPatchValidationFailure(repositoryId, "{\"repositoryUrl\":\" \"}");
    assertRepositoryPatchValidationFailure(
        repositoryId, "{\"repositoryUrl\":\"" + "x".repeat(2049) + "\"}");
    assertRepositoryPatchValidationFailure(repositoryId, "{\"defaultBranch\":\" \"}");
    assertRepositoryPatchValidationFailure(
        repositoryId, "{\"defaultBranch\":\"" + "x".repeat(256) + "\"}");
    assertBadRequest(
        mvc.patch()
            .uri(
                "/api/1/projects/{projectId}/repositories/{repositoryId}", PROJECT_ID, repositoryId)
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"provider\":\"gitlab\"}"));
    verify(updateProjectRepositoryService, never()).update(any(), any(), any(), any());
  }

  @Test
  void rejectsMalformedRepositoryPatchInputs() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    assertMissingOwnerHeader(
        mvc.patch()
            .uri(
                "/api/1/projects/{projectId}/repositories/{repositoryId}", PROJECT_ID, repositoryId)
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Renamed\"}"));
    assertInvalidHttpInput(
        mvc.patch()
            .uri(
                "/api/1/projects/{projectId}/repositories/{repositoryId}", PROJECT_ID, repositoryId)
            .header("X-User-Id", "not-a-uuid")
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Renamed\"}"));
    assertInvalidHttpInput(
        mvc.patch()
            .uri("/api/1/projects/not-a-uuid/repositories/{repositoryId}", repositoryId)
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Renamed\"}"));
    assertInvalidHttpInput(
        mvc.patch()
            .uri("/api/1/projects/{projectId}/repositories/not-a-uuid", PROJECT_ID)
            .header("X-User-Id", OWNER_ID.toString())
            .contentType(MediaType.APPLICATION_JSON)
            .content("{\"name\":\"Renamed\"}"));
    verify(updateProjectRepositoryService, never()).update(any(), any(), any(), any());
  }

  @Test
  void mapsRepositoryPatchNotFoundErrors() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    given(
            updateProjectRepositoryService.update(
                eq(PROJECT_ID), eq(repositoryId), eq(OWNER_ID), any()))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"name\":\"Renamed\"}"))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Project not found");

    given(
            updateProjectRepositoryService.update(
                eq(PROJECT_ID), eq(repositoryId), eq(OWNER_ID), any()))
        .willThrow(new RepositoryNotFoundException(repositoryId));
    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"name\":\"Renamed\"}"))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Repository not found");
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
  void deletesRepository() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");

    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NO_CONTENT)
        .hasBodyTextEqualTo("");

    verify(deleteProjectRepositoryService).delete(PROJECT_ID, repositoryId, OWNER_ID);
  }

  @Test
  void deletesComponent() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");

    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}", PROJECT_ID, componentId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NO_CONTENT)
        .hasBodyTextEqualTo("");

    verify(deleteProjectComponentService).delete(PROJECT_ID, componentId, OWNER_ID);
  }

  @Test
  void deletesDatabaseTable() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    UUID tableId = UUID.fromString("55555555-5555-5555-5555-555555555555");

    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}/database-tables/{databaseTableId}",
                    PROJECT_ID,
                    componentId,
                    tableId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NO_CONTENT)
        .hasBodyTextEqualTo("");

    verify(deleteDatabaseTableService).delete(PROJECT_ID, componentId, tableId, OWNER_ID);
  }

  @Test
  void mapsDatabaseTableDeleteErrors() {
    UUID componentId = UUID.randomUUID();
    UUID tableId = UUID.randomUUID();
    String url =
        "/api/1/projects/{projectId}/components/{componentId}/database-tables/{databaseTableId}";

    org.mockito.BDDMockito.willThrow(new ProjectNotFoundException(PROJECT_ID))
        .given(deleteDatabaseTableService)
        .delete(PROJECT_ID, componentId, tableId, OWNER_ID);
    assertThat(
            mvc.delete()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Project not found");

    org.mockito.BDDMockito.willThrow(new ComponentNotFoundException(componentId))
        .given(deleteDatabaseTableService)
        .delete(PROJECT_ID, componentId, tableId, OWNER_ID);
    assertThat(
            mvc.delete()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Component not found");

    org.mockito.BDDMockito.willThrow(new InvalidRequestException("not a database component"))
        .given(deleteDatabaseTableService)
        .delete(PROJECT_ID, componentId, tableId, OWNER_ID);
    assertThat(
            mvc.delete()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Invalid request");

    org.mockito.BDDMockito.willThrow(new DatabaseTableNotFoundException(tableId))
        .given(deleteDatabaseTableService)
        .delete(PROJECT_ID, componentId, tableId, OWNER_ID);
    assertThat(
            mvc.delete()
                .uri(url, PROJECT_ID, componentId, tableId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Database table not found");
  }

  @Test
  void mapsComponentDeleteNotFoundAndConflict() {
    UUID componentId = UUID.fromString("44444444-4444-4444-4444-444444444444");
    givenComponentDeleteFailure(new ProjectNotFoundException(PROJECT_ID), componentId);
    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}", PROJECT_ID, componentId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Project not found");

    givenComponentDeleteFailure(new ComponentNotFoundException(componentId), componentId);
    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}", PROJECT_ID, componentId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Component not found");

    givenComponentDeleteFailure(new ComponentInUseException(componentId), componentId);
    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/components/{componentId}", PROJECT_ID, componentId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.CONFLICT)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Component in use");
  }

  @Test
  void rejectsMalformedRepositoryDeleteInputs() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    assertMissingOwnerHeader(
        mvc.delete()
            .uri(
                "/api/1/projects/{projectId}/repositories/{repositoryId}",
                PROJECT_ID,
                repositoryId));
    assertInvalidHttpInput(
        mvc.delete()
            .uri(
                "/api/1/projects/{projectId}/repositories/{repositoryId}", PROJECT_ID, repositoryId)
            .header("X-User-Id", "not-a-uuid"));
    assertInvalidHttpInput(
        mvc.delete()
            .uri("/api/1/projects/not-a-uuid/repositories/{repositoryId}", repositoryId)
            .header("X-User-Id", OWNER_ID.toString()));
    assertInvalidHttpInput(
        mvc.delete()
            .uri("/api/1/projects/{projectId}/repositories/not-a-uuid", PROJECT_ID)
            .header("X-User-Id", OWNER_ID.toString()));
    verify(deleteProjectRepositoryService, never()).delete(any(), any(), any());
  }

  @Test
  void mapsRepositoryDeleteNotFoundAndConflict() {
    UUID repositoryId = UUID.fromString("33333333-3333-3333-3333-333333333333");
    givenDeleteFailure(new ProjectNotFoundException(PROJECT_ID), repositoryId);
    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Project not found");

    givenDeleteFailure(new RepositoryNotFoundException(repositoryId), repositoryId);
    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Repository not found");

    givenDeleteFailure(new RepositoryInUseException(repositoryId), repositoryId);
    assertThat(
            mvc.delete()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.CONFLICT)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Repository in use");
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

  private static String validRepositoryCreateJson() {
    return """
        {
          "name": "API",
          "repositoryUrl": "https://github.com/garage/api",
          "provider": "github"
        }
        """;
  }

  private void assertRepositoryValidationFailure(String content, String field) {
    assertThat(
            mvc.post()
                .uri("/api/1/projects/{projectId}/repositories", PROJECT_ID)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(content))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.title").isEqualTo("Validation failed");
              assertThat(body).hasPath("$.errors." + field);
            });
  }

  private void assertRepositoryPatchValidationFailure(UUID repositoryId, String content) {
    assertThat(
            mvc.patch()
                .uri(
                    "/api/1/projects/{projectId}/repositories/{repositoryId}",
                    PROJECT_ID,
                    repositoryId)
                .header("X-User-Id", OWNER_ID.toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(content))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Validation failed");
  }

  private void givenDeleteFailure(RuntimeException exception, UUID repositoryId) {
    org.mockito.BDDMockito.willThrow(exception)
        .given(deleteProjectRepositoryService)
        .delete(PROJECT_ID, repositoryId, OWNER_ID);
  }

  private void givenComponentDeleteFailure(RuntimeException exception, UUID componentId) {
    org.mockito.BDDMockito.willThrow(exception)
        .given(deleteProjectComponentService)
        .delete(PROJECT_ID, componentId, OWNER_ID);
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
