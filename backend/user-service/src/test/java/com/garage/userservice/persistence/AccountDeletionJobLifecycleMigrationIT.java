package com.garage.userservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.UUID;
import org.flywaydb.core.Flyway;
import org.flywaydb.core.api.MigrationVersion;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.utility.DockerImageName;

@Testcontainers
class AccountDeletionJobLifecycleMigrationIT {

  @Container
  private static final PostgreSQLContainer<?> POSTGRES =
      new PostgreSQLContainer<>(DockerImageName.parse("postgres:17-alpine"));

  private static JdbcTemplate jdbcTemplate;
  private static UUID legacyJobId;

  @BeforeAll
  static void migrateFromRetryOutboxSchema() {
    var dataSource =
        new DriverManagerDataSource(
            POSTGRES.getJdbcUrl(), POSTGRES.getUsername(), POSTGRES.getPassword());
    jdbcTemplate = new JdbcTemplate(dataSource);
    Flyway.configure()
        .dataSource(dataSource)
        .target(MigrationVersion.fromVersion("4"))
        .load()
        .migrate();
    legacyJobId = UUID.randomUUID();
    jdbcTemplate.update(
        "INSERT INTO account_deletion_jobs (id, user_id) VALUES (?, ?)",
        legacyJobId,
        UUID.randomUUID());
    Flyway.configure().dataSource(dataSource).load().migrate();
  }

  @Test
  void backfillsLifecycleMetadataForExistingJobs() {
    var lifecycle =
        jdbcTemplate.queryForMap(
            """
            SELECT status, requested_at, updated_at, processing_started_at,
                   completed_at, failed_at, failure_code
            FROM account_deletion_jobs
            WHERE id = ?
            """,
            legacyJobId);

    assertThat(lifecycle.get("status")).isEqualTo("PENDING");
    assertThat(lifecycle.get("updated_at")).isEqualTo(lifecycle.get("requested_at"));
    assertThat(lifecycle.get("processing_started_at")).isNull();
    assertThat(lifecycle.get("completed_at")).isNull();
    assertThat(lifecycle.get("failed_at")).isNull();
    assertThat(lifecycle.get("failure_code")).isNull();
  }

  @Test
  void permitsHistoryButEnforcesOneActiveJobPerUser() {
    UUID userId = UUID.randomUUID();
    jdbcTemplate.update(
        """
        INSERT INTO account_deletion_jobs (id, user_id, status, completed_at)
        VALUES (?, ?, 'COMPLETED', now())
        """,
        UUID.randomUUID(),
        userId);
    jdbcTemplate.update(
        "INSERT INTO account_deletion_jobs (id, user_id) VALUES (?, ?)", UUID.randomUUID(), userId);

    assertThatThrownBy(
            () ->
                jdbcTemplate.update(
                    """
                    INSERT INTO account_deletion_jobs (id, user_id, status, processing_started_at)
                    VALUES (?, ?, 'PROCESSING', now())
                    """,
                    UUID.randomUUID(),
                    userId))
        .isInstanceOf(DataIntegrityViolationException.class);
  }

  @Test
  void rejectsUnsanitizedOrInconsistentFailureData() {
    assertThatThrownBy(
            () ->
                jdbcTemplate.update(
                    """
                    INSERT INTO account_deletion_jobs
                        (id, user_id, status, failed_at, failure_code)
                    VALUES (?, ?, 'FAILED', now(), 'timeout: connection details')
                    """,
                    UUID.randomUUID(),
                    UUID.randomUUID()))
        .isInstanceOf(DataIntegrityViolationException.class);

    assertThatThrownBy(
            () ->
                jdbcTemplate.update(
                    """
                    INSERT INTO account_deletion_jobs (id, user_id, status)
                    VALUES (?, ?, 'COMPLETED')
                    """,
                    UUID.randomUUID(),
                    UUID.randomUUID()))
        .isInstanceOf(DataIntegrityViolationException.class);
  }

  @Test
  void preservesCompletedJobAfterUserIsHardDeleted() {
    UUID userId = UUID.randomUUID();
    UUID jobId = UUID.randomUUID();
    jdbcTemplate.update(
        """
        INSERT INTO users (id, auth0_issuer, auth0_sub, email, display_name)
        VALUES (?, 'https://issuer.example/', ?, 'history@example.com', 'History')
        """,
        userId,
        "auth0|" + userId);
    jdbcTemplate.update(
        """
        INSERT INTO account_deletion_jobs (id, user_id, status, completed_at)
        VALUES (?, ?, 'COMPLETED', now())
        """,
        jobId,
        userId);

    jdbcTemplate.update("DELETE FROM users WHERE id = ?", userId);

    assertThat(
            jdbcTemplate.queryForObject(
                "SELECT count(*) FROM account_deletion_jobs WHERE id = ?", Integer.class, jobId))
        .isEqualTo(1);
  }
}
