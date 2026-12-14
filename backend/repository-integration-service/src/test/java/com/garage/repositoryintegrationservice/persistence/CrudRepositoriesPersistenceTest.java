package com.garage.repositoryintegrationservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.persistence.repository.CodeRepositoryCrudRepository;
import com.garage.repositoryintegrationservice.persistence.repository.ProjectIntegrationCrudRepository;
import com.garage.repositoryintegrationservice.support.PostgresTestContainer;
import java.sql.Timestamp;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;

/** Runs the shared lookups against real PostgreSQL. */
@DataJpaTest
@ActiveProfiles("dev-local")
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class CrudRepositoriesPersistenceTest extends PostgresTestContainer {

  private static final UUID PROJECT = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID OTHER_PROJECT = UUID.fromString("33333333-3333-3333-3333-333333333333");

  @Autowired private TestEntityManager entityManager;
  @Autowired private JdbcTemplate jdbcTemplate;
  @Autowired private CodeRepositoryCrudRepository repositories;
  @Autowired private ProjectIntegrationCrudRepository integrations;

  @Test
  void findsALinkedRepositoryOnlyThroughItsOwnProject() {
    CodeRepository linked =
        entityManager.persistFlushFind(repository(PROJECT, SourceControlProvider.GITHUB));

    assertThat(repositories.findByRepositoryIdAndProjectId(linked.getRepositoryId(), PROJECT))
        .get()
        .extracting(CodeRepository::getRepositoryUrl)
        .isEqualTo("https://github.com/acme/app");
    assertThat(repositories.findByRepositoryIdAndProjectId(linked.getRepositoryId(), OTHER_PROJECT))
        .isEmpty();
    assertThat(repositories.findByRepositoryIdAndProjectId(UUID.randomUUID(), PROJECT)).isEmpty();
  }

  @Test
  void listsAProjectsRepositoriesOldestFirstAndNoOneElses() {
    CodeRepository bitbucket =
        entityManager.persistAndFlush(repository(PROJECT, SourceControlProvider.BITBUCKET));
    CodeRepository github =
        entityManager.persistAndFlush(repository(PROJECT, SourceControlProvider.GITHUB));
    entityManager.persistAndFlush(repository(OTHER_PROJECT, SourceControlProvider.GITHUB));
    // Set the link times explicitly so the order does not depend on clock resolution.
    linkedAt(bitbucket, "2026-01-02T00:00:00Z");
    linkedAt(github, "2026-01-01T00:00:00Z");
    entityManager.clear();

    assertThat(repositories.findAllByProjectIdOrderByCreatedAtAscRepositoryIdAsc(PROJECT))
        .extracting(CodeRepository::getRepositoryId)
        .containsExactly(github.getRepositoryId(), bitbucket.getRepositoryId());
    assertThat(repositories.findAllByProjectIdOrderByCreatedAtAscRepositoryIdAsc(UUID.randomUUID()))
        .isEmpty();
  }

  @Test
  void findsAProjectsIntegrationForOneProvider() {
    ProjectIntegration github =
        entityManager.persistFlushFind(
            new ProjectIntegration(PROJECT, SourceControlProvider.GITHUB));
    entityManager.persistAndFlush(
        new ProjectIntegration(OTHER_PROJECT, SourceControlProvider.BITBUCKET));

    assertThat(integrations.findByProjectIdAndProvider(PROJECT, SourceControlProvider.GITHUB))
        .get()
        .extracting(ProjectIntegration::getIntegrationId)
        .isEqualTo(github.getIntegrationId());
    assertThat(integrations.findByProjectIdAndProvider(PROJECT, SourceControlProvider.BITBUCKET))
        .isEmpty();
    assertThat(integrations.findByProjectIdAndProvider(OTHER_PROJECT, SourceControlProvider.GITHUB))
        .isEmpty();
  }

  @Test
  void stillFindsADisconnectedIntegrationSoCallersCanCheckItsStatus() {
    ProjectIntegration integration = new ProjectIntegration(PROJECT, SourceControlProvider.GITHUB);
    integration.deactivate();
    entityManager.persistAndFlush(integration);
    entityManager.clear();

    assertThat(integrations.findByProjectIdAndProvider(PROJECT, SourceControlProvider.GITHUB))
        .get()
        .extracting(ProjectIntegration::isActive)
        .isEqualTo(false);
  }

  private void linkedAt(CodeRepository repository, String instant) {
    jdbcTemplate.update(
        "update repository_integration.code_repositories set created_at = ?"
            + " where repository_id = ?",
        Timestamp.from(Instant.parse(instant)),
        repository.getRepositoryId());
  }

  private static CodeRepository repository(UUID projectId, SourceControlProvider provider) {
    String host = provider == SourceControlProvider.GITHUB ? "github.com" : "bitbucket.org";
    return new CodeRepository(projectId, provider, "app", "https://" + host + "/acme/app", "main");
  }
}
