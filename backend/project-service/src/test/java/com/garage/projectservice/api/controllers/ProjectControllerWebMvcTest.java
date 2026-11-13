package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.createcomponent.dto.CreateProjectComponentRequest;
import com.garage.projectservice.createcomponent.service.CreateProjectComponentService;
import com.garage.projectservice.createdatabasetable.dto.CreateDatabaseTableRequest;
import com.garage.projectservice.createdatabasetable.service.CreateDatabaseTableService;
import com.garage.projectservice.createproject.dto.CreateProjectRequest;
import com.garage.projectservice.createproject.service.CreateProjectService;
import com.garage.projectservice.deletedatabasetable.service.DeleteDatabaseTableService;
import com.garage.projectservice.deleteproject.service.DeleteProjectService;
import com.garage.projectservice.deleteprojectcomponent.service.DeleteProjectComponentService;
import com.garage.projectservice.getdatabasetable.service.GetDatabaseTableService;
import com.garage.projectservice.getproject.service.GetProjectService;
import com.garage.projectservice.getprojectcomponent.service.GetProjectComponentService;
import com.garage.projectservice.getprojectcontext.service.GetProjectContextService;
import com.garage.projectservice.getprojectdetails.service.GetProjectDetailsService;
import com.garage.projectservice.listdatabasetables.service.ListDatabaseTablesService;
import com.garage.projectservice.listprojectcomponents.service.ListProjectComponentsService;
import com.garage.projectservice.listprojects.service.ListProjectsService;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.DatabaseTableNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.updatedatabasetable.dto.UpdateDatabaseTableRequest;
import com.garage.projectservice.updatedatabasetable.service.UpdateDatabaseTableService;
import com.garage.projectservice.updateproject.service.UpdateProjectService;
import com.garage.projectservice.updateprojectcomponent.dto.UpdateProjectComponentRequest;
import com.garage.projectservice.updateprojectcomponent.service.UpdateProjectComponentService;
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

  @MockitoBean private CreateProjectComponentService createProjectComponentService;

  @MockitoBean private CreateDatabaseTableService createDatabaseTableService;

  @MockitoBean private ListDatabaseTablesService listDatabaseTablesService;

  @MockitoBean private GetDatabaseTableService getDatabaseTableService;

  @MockitoBean private ListProjectComponentsService listProjectComponentsService;

  @MockitoBean private GetProjectComponentService getProjectComponentService;

  @MockitoBean private GetProjectService getProjectService;

  @MockitoBean private GetProjectContextService getProjectContextService;

  @MockitoBean private GetProjectDetailsService getProjectDetailsService;

  @MockitoBean private ListProjectsService listProjectsService;

  @MockitoBean private UpdateProjectService updateProjectService;

  @MockitoBean private UpdateProjectComponentService updateProjectComponentService;

  @MockitoBean private UpdateDatabaseTableService updateDatabaseTableService;

  @MockitoBean private DeleteProjectService deleteProjectService;

  @MockitoBean private DeleteDatabaseTableService deleteDatabaseTableService;

  @MockitoBean private DeleteProjectComponentService deleteProjectComponentService;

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
                      "description": " Order data ",
                      "columns": [
                        {"name": "id", "dataType": "UUID", "nullable": false, "primaryKey": true}
                      ],
                      "foreignKeys": []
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
