package com.garage.projectservice.getprojectcontext.cache;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.createproject.repository.CreateProjectRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.support.RedisCacheTestContainers;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.web.servlet.client.RestTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
class ProjectContextCacheRedisFailureIT extends RedisCacheTestContainers {

  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");

  @Autowired private RestTestClient restClient;
  @Autowired private CreateProjectRepository projectRepository;
  @Autowired private JdbcTemplate jdbcTemplate;

  @BeforeEach
  void cleanDatabase() {
    jdbcTemplate.execute("truncate table projects cascade");
  }

  @Test
  void contextReadsFallBackToPostgresWhenRedisIsStopped() {
    Project project =
        projectRepository.saveAndFlush(
            new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MONOLITH));

    ProjectContextResponse before = getContext(project.getProjectId());
    assertThat(before.project().name()).isEqualTo("Garage");

    REDIS.stop();
    try {
      ProjectContextResponse duringOutage = getContext(project.getProjectId());
      assertThat(duringOutage).isEqualTo(before);
    } finally {
      REDIS.start();
    }
  }

  private ProjectContextResponse getContext(UUID projectId) {
    return restClient
        .get()
        .uri("/api/v1/projects/{projectId}/context", projectId)
        .header("X-User-Id", OWNER_ID.toString())
        .exchange()
        .expectStatus()
        .isOk()
        .expectBody(ProjectContextResponse.class)
        .returnResult()
        .getResponseBody();
  }
}
