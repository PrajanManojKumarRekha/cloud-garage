package com.garage.projectservice.getprojectcontext.cache;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.config.CacheConfiguration;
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
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.web.servlet.client.RestTestClient;
import org.springframework.transaction.support.TransactionTemplate;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
class ProjectContextCacheInvalidationIT extends RedisCacheTestContainers {

  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");

  @Autowired private RestTestClient restClient;
  @Autowired private CreateProjectRepository projectRepository;
  @Autowired private JdbcTemplate jdbcTemplate;
  @Autowired private StringRedisTemplate redis;
  @Autowired private ProjectContextCacheInvalidator invalidator;
  @Autowired private TransactionTemplate transactionTemplate;

  @BeforeEach
  void cleanState() {
    jdbcTemplate.execute("truncate table projects cascade");
    redis.execute(
        connection -> {
          connection.serverCommands().flushAll();
          return null;
        },
        true);
  }

  @Test
  void projectUpdateEvictsCachedContextAfterCommit() {
    Project project = persistProject("Before");
    assertThat(getContext(project.getProjectId()).project().name()).isEqualTo("Before");
    assertThat(redis.hasKey(cacheKey(project))).isTrue();

    restClient
        .patch()
        .uri("/api/v1/projects/{projectId}", project.getProjectId())
        .header("X-User-Id", OWNER_ID.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .body(
            """
            {"name":"After"}
            """)
        .exchange()
        .expectStatus()
        .isOk();

    assertThat(redis.hasKey(cacheKey(project))).isFalse();
    assertThat(getContext(project.getProjectId()).project().name()).isEqualTo("After");
  }

  @Test
  void componentCreateEvictsCachedContext() {
    Project project = persistProject("Garage");
    getContext(project.getProjectId());
    assertThat(redis.hasKey(cacheKey(project))).isTrue();

    restClient
        .post()
        .uri("/api/v1/projects/{projectId}/components", project.getProjectId())
        .header("X-User-Id", OWNER_ID.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .body(
            """
            {
              "name": "Garage API",
              "componentType": "service",
              "description": "API",
              "technology": "Java",
              "sourcePath": "services/api"
            }
            """)
        .exchange()
        .expectStatus()
        .isCreated();

    assertThat(redis.hasKey(cacheKey(project))).isFalse();
    assertThat(getContext(project.getProjectId()).components())
        .singleElement()
        .extracting("name")
        .isEqualTo("Garage API");
  }

  @Test
  void rolledBackWriteDoesNotEvictCache() {
    Project project = persistProject("Stable");
    getContext(project.getProjectId());
    assertThat(redis.hasKey(cacheKey(project))).isTrue();

    try {
      transactionTemplate.executeWithoutResult(
          status -> {
            jdbcTemplate.update(
                "update projects set name = ? where project_id = ?",
                "ShouldRollback",
                project.getProjectId());
            invalidator.invalidate(project.getProjectId());
            throw new IllegalStateException("force rollback");
          });
    } catch (IllegalStateException ignored) {
      // expected
    }

    assertThat(redis.hasKey(cacheKey(project))).isTrue();
    assertThat(getContext(project.getProjectId()).project().name()).isEqualTo("Stable");
  }

  @Test
  void untrustedProjectsDoNotServeStaleRedisEntries() {
    Project project = persistProject("Cached");
    getContext(project.getProjectId());
    assertThat(redis.hasKey(cacheKey(project))).isTrue();

    // Outcome of a failed eviction: Redis still holds the old entry, but the project is untrusted.
    invalidator.markUntrusted(project.getProjectId());
    jdbcTemplate.update(
        "update projects set name = ? where project_id = ?", "Fresh", project.getProjectId());

    assertThat(getContext(project.getProjectId()).project().name()).isEqualTo("Fresh");
    assertThat(invalidator.isUntrusted(project.getProjectId())).isFalse();
  }

  private Project persistProject(String name) {
    return projectRepository.saveAndFlush(
        new Project(OWNER_ID, name, "Description", ArchitectureType.MICROSERVICES));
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

  private static String cacheKey(Project project) {
    return CacheConfiguration.PROJECT_CONTEXT_CACHE_NAME + "::" + project.getProjectId();
  }
}
