package com.garage.projectservice.metrics;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.createproject.repository.CreateProjectRepository;
import com.garage.projectservice.support.PostgresTestContainer;
import io.micrometer.core.instrument.MeterRegistry;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.client.RestTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
@ActiveProfiles("dev-cloud")
@TestPropertySource(properties = "garage.management.expose-metrics=true")
class ProjectContextHttpMetricsIT extends PostgresTestContainer {

  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");

  @Autowired private RestTestClient restClient;
  @Autowired private CreateProjectRepository repository;
  @Autowired private MeterRegistry meterRegistry;

  @BeforeEach
  void cleanDatabase() {
    repository.deleteAll();
  }

  @Test
  void getProjectContextIncrementsHttpTimerAndExportsPrometheusSeries() {
    ProjectResponse created = createProject(OWNER_ID, "Bench", "desc", "monolith");
    UUID projectId = created.id();

    var timerSearch =
        meterRegistry
            .find(ProjectHttpMetrics.HTTP_REQUEST)
            .tag("method", "GET")
            .tag("status", "200");
    long before = timerSearch.timer() == null ? 0L : timerSearch.timer().count();

    restClient
        .get()
        .uri("/api/v1/projects/{projectId}/context", projectId)
        .header("X-User-Id", OWNER_ID.toString())
        .exchange()
        .expectStatus()
        .isOk();

    var afterSearch =
        meterRegistry
            .find(ProjectHttpMetrics.HTTP_REQUEST)
            .tag("method", "GET")
            .tag("status", "200");
    assertThat(afterSearch.timer()).isNotNull();
    assertThat(afterSearch.timer().count()).isEqualTo(before + 1);
    assertThat(meterRegistry.find("garage.project.context.get").timer().count()).isEqualTo(1);

    String body =
        restClient
            .get()
            .uri("/actuator/prometheus")
            .exchange()
            .expectStatus()
            .isOk()
            .expectBody(String.class)
            .returnResult()
            .getResponseBody();

    assertThat(body).contains("garage_project_http_seconds");
    assertThat(body).contains("status=\"200\"");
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
}
