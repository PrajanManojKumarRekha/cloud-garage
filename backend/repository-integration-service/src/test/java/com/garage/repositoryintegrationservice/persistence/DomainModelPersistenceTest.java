package com.garage.repositoryintegrationservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.IntegrationStatus;
import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.support.PostgresTestContainer;
import jakarta.persistence.PersistenceException;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;

/** Runs the Flyway schema against real PostgreSQL and checks the entities map onto it. */
@DataJpaTest
@ActiveProfiles("dev-local")
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class DomainModelPersistenceTest extends PostgresTestContainer {

  private static final String SCHEMA = "repository_integration";
  private static final UUID PROJECT = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID OWNER = UUID.fromString("22222222-2222-2222-2222-222222222222");

  @Autowired private TestEntityManager entityManager;

  @Autowired private JdbcTemplate jdbcTemplate;

  @Test
  void flywayCreatesTablesInTheServiceSchema() {
    List<String> tables =
        jdbcTemplate.queryForList(
            "select table_name from information_schema.tables where table_schema = ?",
            String.class,
            SCHEMA);

    assertThat(tables)
        .contains(
            "flyway_schema_history", "oauth_states", "project_integrations", "code_repositories");
  }

  @Test
  void storesProviderAndStatusByEnumName() {
    ProjectIntegration saved =
        entityManager.persistFlushFind(
            new ProjectIntegration(PROJECT, SourceControlProvider.BITBUCKET));

    String stored =
        jdbcTemplate.queryForObject(
            "select provider || ':' || status from repository_integration.project_integrations"
                + " where integration_id = ?",
            String.class,
            saved.getIntegrationId());

    assertThat(stored).isEqualTo("BITBUCKET:ACTIVE");
    assertThat(saved.getStatus()).isEqualTo(IntegrationStatus.ACTIVE);
    assertThat(saved.getCreatedAt()).isNotNull();
    assertThat(saved.getUpdatedAt()).isNotNull();
  }

  @Test
  void oauthStateRoundTrips() {
    // PostgreSQL keeps microseconds, so drop any nanoseconds before comparing.
    Instant expiresAt = Instant.now().plus(10, ChronoUnit.MINUTES).truncatedTo(ChronoUnit.MICROS);
    entityManager.persistAndFlush(
        new OAuthState("state-1", PROJECT, OWNER, SourceControlProvider.GITHUB, expiresAt));
    entityManager.clear();

    OAuthState found = entityManager.find(OAuthState.class, "state-1");

    assertThat(found.matches(PROJECT, OWNER, SourceControlProvider.GITHUB)).isTrue();
    assertThat(found.getExpiresAt()).isEqualTo(expiresAt);
  }

  @Test
  void codeRepositoryRoundTrips() {
    CodeRepository saved = entityManager.persistFlushFind(repository("garage"));

    assertThat(saved.getRepositoryId()).isNotNull();
    assertThat(saved.getProvider()).isEqualTo(SourceControlProvider.GITHUB);
    assertThat(saved.getRepositoryUrl()).isEqualTo("https://github.com/acme/garage");
    assertThat(saved.getDefaultBranch()).isEqualTo("develop");
  }

  @Test
  void rejectsSecondIntegrationForSameProjectAndProvider() {
    entityManager.persistAndFlush(new ProjectIntegration(PROJECT, SourceControlProvider.GITHUB));

    assertThatThrownBy(
            () ->
                entityManager.persistAndFlush(
                    new ProjectIntegration(PROJECT, SourceControlProvider.GITHUB)))
        .isInstanceOf(PersistenceException.class);
  }

  @Test
  void rejectsSecondLinkedRepositoryForSameProjectAndProvider() {
    entityManager.persistAndFlush(repository("first"));

    assertThatThrownBy(() -> entityManager.persistAndFlush(repository("second")))
        .isInstanceOf(PersistenceException.class);
  }

  @Test
  void rejectsProviderValuesOutsideTheEnum() {
    assertThatThrownBy(
            () ->
                jdbcTemplate.update(
                    "insert into repository_integration.project_integrations"
                        + " (project_id, provider) values (?, 'github')",
                    PROJECT))
        .isInstanceOf(DataIntegrityViolationException.class);
  }

  private static CodeRepository repository(String name) {
    return new CodeRepository(
        PROJECT, SourceControlProvider.GITHUB, name, "https://github.com/acme/" + name, "develop");
  }
}
