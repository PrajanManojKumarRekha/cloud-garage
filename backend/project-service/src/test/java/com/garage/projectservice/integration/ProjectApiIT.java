package com.garage.projectservice.integration;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.createproject.repository.CreateProjectRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.web.servlet.client.RestTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
class ProjectApiIT extends PostgresTestContainer {

  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID SECOND_OWNER_ID =
      UUID.fromString("22222222-2222-2222-2222-222222222222");

  @Autowired private RestTestClient restClient;

  @Autowired private CreateProjectRepository repository;

  @Autowired private JdbcTemplate jdbcTemplate;

  @BeforeEach
  void cleanDatabase() {
    repository.deleteAll();
  }

  @Nested
  class CreateProject {

    @Test
    void createsAndPersistsProjectWithOwner() {
      ProjectResponse response =
          createProject(OWNER_ID, " Cloud Garage ", " Description ", " MICROSERVICES ");

      assertThat(response.id()).isNotNull();
      assertThat(response.name()).isEqualTo("Cloud Garage");
      assertThat(response.description()).isEqualTo("Description");
      assertThat(response.architectureType()).isEqualTo("microservices");
      UUID storedOwner =
          jdbcTemplate.queryForObject(
              "select owner_user_id from projects where project_id = ?", UUID.class, response.id());
      assertThat(storedOwner).isEqualTo(OWNER_ID);
    }

    @Test
    void rejectsMissingAndMalformedOwnerHeader() {
      restClient
          .post()
          .uri("/api/1/projects")
          .contentType(MediaType.APPLICATION_JSON)
          .body(validCreateJson())
          .exchange()
          .expectStatus()
          .isBadRequest()
          .expectBody()
          .jsonPath("$.detail")
          .isEqualTo("Required request header 'X-User-Id' is missing");
      restClient
          .post()
          .uri("/api/1/projects")
          .header("X-User-Id", "invalid")
          .contentType(MediaType.APPLICATION_JSON)
          .body(validCreateJson())
          .exchange()
          .expectStatus()
          .isBadRequest();
    }

    @Test
    void rejectsValidationMalformedJsonAndUnknownProperties() {
      assertCreateBadRequest(
          """
          {"name":" ","description":null,"architectureType":"distributed"}
          """);
      assertCreateBadRequest("{");
      assertCreateBadRequest(
          """
          {
            "name":"Garage",
            "description":"Description",
            "architectureType":"monolith",
            "unexpected":true
          }
          """);
      assertThat(repository.count()).isZero();
    }
  }

  @Nested
  class GetProject {

    @Test
    void retrievesActiveProject() {
      Project project = persist("Garage", "Description", ArchitectureType.HYBRID, OWNER_ID);

      restClient
          .get()
          .uri("/api/1/projects/{projectId}", project.getProjectId())
          .header("X-User-Id", OWNER_ID.toString())
          .exchange()
          .expectStatus()
          .isOk()
          .expectBody(ProjectResponse.class)
          .value(
              response -> {
                assertThat(response.id()).isEqualTo(project.getProjectId());
                assertThat(response.architectureType()).isEqualTo("hybrid");
              });
    }

    @Test
    void returnsNotFoundForUnknownAndDeletedProjects() {
      assertGetNotFound(UUID.randomUUID(), OWNER_ID);
      Project deleted = persist("Deleted", "Description", ArchitectureType.MONOLITH, OWNER_ID);
      deleted.markDeleted();
      repository.saveAndFlush(deleted);
      assertGetNotFound(deleted.getProjectId(), OWNER_ID);
    }

    @Test
    void cannotRetrieveAnotherOwnersProject() {
      Project project = persist("Private", "Description", ArchitectureType.MONOLITH, OWNER_ID);

      assertGetNotFound(project.getProjectId(), SECOND_OWNER_ID);
    }
  }

  @Nested
  class PatchProject {

    @Test
    void partiallyUpdatesProjectAndPreservesOmittedFields() {
      Project project = persist("Before", "Keep me", ArchitectureType.MONOLITH, OWNER_ID);

      restClient
          .patch()
          .uri("/api/1/projects/{projectId}", project.getProjectId())
          .header("X-User-Id", OWNER_ID.toString())
          .contentType(MediaType.APPLICATION_JSON)
          .body("{\"name\":\"After\"}")
          .exchange()
          .expectStatus()
          .isOk()
          .expectBody(ProjectResponse.class)
          .value(
              response -> {
                assertThat(response.name()).isEqualTo("After");
                assertThat(response.description()).isEqualTo("Keep me");
                assertThat(response.architectureType()).isEqualTo("monolith");
              });

      Project reloaded = repository.findById(project.getProjectId()).orElseThrow();
      assertThat(reloaded.getName()).isEqualTo("After");
      assertThat(reloaded.getDescription()).isEqualTo("Keep me");
      assertThat(reloaded.getArchitectureType()).isEqualTo(ArchitectureType.MONOLITH);
    }

    @Test
    void clearsDescription() {
      Project project = persist("Garage", "Before", ArchitectureType.MONOLITH, OWNER_ID);

      restClient
          .patch()
          .uri("/api/1/projects/{projectId}", project.getProjectId())
          .header("X-User-Id", OWNER_ID.toString())
          .contentType(MediaType.APPLICATION_JSON)
          .body("{\"description\":\"\"}")
          .exchange()
          .expectStatus()
          .isOk();

      assertThat(repository.findById(project.getProjectId()).orElseThrow().getDescription())
          .isEmpty();
    }

    @Test
    void rejectsInvalidAndUnknownProjectUpdates() {
      Project project = persist("Garage", "Description", ArchitectureType.MONOLITH, OWNER_ID);
      assertPatchBadRequest(project.getProjectId(), "{}");
      assertPatchBadRequest(project.getProjectId(), "{\"name\":null}");
      assertPatchBadRequest(project.getProjectId(), "{\"architectureType\":\"MONOLITH\"}");

      restClient
          .patch()
          .uri("/api/1/projects/{projectId}", UUID.randomUUID())
          .header("X-User-Id", OWNER_ID.toString())
          .contentType(MediaType.APPLICATION_JSON)
          .body("{\"name\":\"After\"}")
          .exchange()
          .expectStatus()
          .isNotFound();
    }

    @Test
    void cannotUpdateAnotherOwnersProject() {
      Project project = persist("Before", "Description", ArchitectureType.MONOLITH, OWNER_ID);

      restClient
          .patch()
          .uri("/api/1/projects/{projectId}", project.getProjectId())
          .header("X-User-Id", SECOND_OWNER_ID.toString())
          .contentType(MediaType.APPLICATION_JSON)
          .body("{\"name\":\"Unauthorized\"}")
          .exchange()
          .expectStatus()
          .isNotFound();

      assertThat(repository.findById(project.getProjectId()).orElseThrow().getName())
          .isEqualTo("Before");
    }
  }

  @Nested
  class DeleteProject {

    @Test
    void softDeletesProjectAndMakesItUnavailable() {
      Project project = persist("Garage", "Description", ArchitectureType.MONOLITH, OWNER_ID);
      UUID projectId = project.getProjectId();

      restTestDelete(projectId, OWNER_ID).expectStatus().isNoContent();

      Project deleted = repository.findById(projectId).orElseThrow();
      assertThat(deleted.getDeletedAt()).isNotNull();
      assertGetNotFound(projectId, OWNER_ID);
      restTestDelete(projectId, OWNER_ID).expectStatus().isNotFound();
    }

    @Test
    void returnsNotFoundForUnknownProject() {
      restTestDelete(UUID.randomUUID(), OWNER_ID).expectStatus().isNotFound();
    }

    @Test
    void cannotDeleteAnotherOwnersProject() {
      Project project = persist("Private", "Description", ArchitectureType.MONOLITH, OWNER_ID);

      restTestDelete(project.getProjectId(), SECOND_OWNER_ID).expectStatus().isNotFound();

      assertThat(repository.findById(project.getProjectId()).orElseThrow().getDeletedAt()).isNull();
    }
  }

  @Nested
  class ListProjects {

    @Test
    void listsOnlyActiveProjectsWithStableSortingAndMetadata() {
      persist("Same", "First", ArchitectureType.MONOLITH, OWNER_ID);
      persist("Same", "Second", ArchitectureType.SERVERLESS, SECOND_OWNER_ID);
      Project deleted = persist("Deleted", "Hidden", ArchitectureType.UNKNOWN, SECOND_OWNER_ID);
      deleted.markDeleted();
      repository.saveAndFlush(deleted);

      restClient
          .get()
          .uri("/api/1/projects?sort=name,asc&size=10")
          .header("X-User-Id", OWNER_ID.toString())
          .exchange()
          .expectStatus()
          .isOk()
          .expectBody()
          .jsonPath("$.content.length()")
          .isEqualTo(1)
          .jsonPath("$.totalElements")
          .isEqualTo(1)
          .jsonPath("$.page")
          .isEqualTo(0)
          .jsonPath("$.size")
          .isEqualTo(10);
    }

    @Test
    void usesDefaultsAndMapsInvalidQueryToProblemDetail() {
      persist("Garage", "Description", ArchitectureType.MONOLITH, OWNER_ID);

      restClient
          .get()
          .uri("/api/1/projects")
          .header("X-User-Id", OWNER_ID.toString())
          .exchange()
          .expectStatus()
          .isOk()
          .expectBody()
          .jsonPath("$.size")
          .isEqualTo(20);
      restClient
          .get()
          .uri("/api/1/projects?size=0")
          .header("X-User-Id", OWNER_ID.toString())
          .exchange()
          .expectStatus()
          .isBadRequest()
          .expectBody()
          .jsonPath("$.title")
          .isEqualTo("Invalid request")
          .jsonPath("$.detail")
          .isEqualTo("size must be between 1 and 100");
    }

    @Test
    void listsOnlyProjectsForSuppliedOwner() {
      createProject(OWNER_ID, "Owner A", "Description", "monolith");
      createProject(SECOND_OWNER_ID, "Owner B", "Description", "serverless");

      restClient
          .get()
          .uri("/api/1/projects")
          .header("X-User-Id", OWNER_ID.toString())
          .exchange()
          .expectStatus()
          .isOk()
          .expectBody()
          .jsonPath("$.totalElements")
          .isEqualTo(1)
          .jsonPath("$.content[0].name")
          .isEqualTo("Owner A");
      assertThat(
              jdbcTemplate.queryForObject(
                  "select count(distinct owner_user_id) from projects", Integer.class))
          .isEqualTo(2);
    }
  }

  private ProjectResponse createProject(
      UUID ownerId, String name, String description, String architectureType) {
    return restClient
        .post()
        .uri("/api/1/projects")
        .header("X-User-Id", ownerId.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .body(
            """
            {
              "name": "%s",
              "description": "%s",
              "architectureType": "%s"
            }
            """
                .formatted(name, description, architectureType))
        .exchange()
        .expectStatus()
        .isCreated()
        .expectBody(ProjectResponse.class)
        .returnResult()
        .getResponseBody();
  }

  private Project persist(
      String name, String description, ArchitectureType architectureType, UUID ownerId) {
    return repository.saveAndFlush(new Project(ownerId, name, description, architectureType));
  }

  private void assertCreateBadRequest(String body) {
    restClient
        .post()
        .uri("/api/1/projects")
        .header("X-User-Id", OWNER_ID.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .body(body)
        .exchange()
        .expectStatus()
        .isBadRequest();
  }

  private void assertPatchBadRequest(UUID projectId, String body) {
    restClient
        .patch()
        .uri("/api/1/projects/{projectId}", projectId)
        .header("X-User-Id", OWNER_ID.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .body(body)
        .exchange()
        .expectStatus()
        .isBadRequest();
  }

  private void assertGetNotFound(UUID projectId, UUID ownerUserId) {
    restClient
        .get()
        .uri("/api/1/projects/{projectId}", projectId)
        .header("X-User-Id", ownerUserId.toString())
        .exchange()
        .expectStatus()
        .isNotFound()
        .expectBody()
        .jsonPath("$.title")
        .isEqualTo("Project not found")
        .jsonPath("$.type")
        .isEqualTo("about:blank");
  }

  private RestTestClient.ResponseSpec restTestDelete(UUID projectId, UUID ownerUserId) {
    return restClient
        .delete()
        .uri("/api/1/projects/{projectId}", projectId)
        .header("X-User-Id", ownerUserId.toString())
        .exchange();
  }

  private static String validCreateJson() {
    return """
        {
          "name":"Garage",
          "description":"Description",
          "architectureType":"monolith"
        }
        """;
  }
}
