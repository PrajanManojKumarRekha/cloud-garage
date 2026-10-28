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
class AccountDeletionMigrationIT {

  @Container
  private static final PostgreSQLContainer<?> POSTGRES =
      new PostgreSQLContainer<>(DockerImageName.parse("postgres:17-alpine"));

  private static JdbcTemplate jdbcTemplate;

  @BeforeAll
  static void migrateFromLifecycleSchema() {
    var dataSource =
        new DriverManagerDataSource(
            POSTGRES.getJdbcUrl(), POSTGRES.getUsername(), POSTGRES.getPassword());
    jdbcTemplate = new JdbcTemplate(dataSource);
    Flyway.configure()
        .dataSource(dataSource)
        .target(MigrationVersion.fromVersion("2"))
        .load()
        .migrate();
    Flyway.configure().dataSource(dataSource).load().migrate();
  }

  @Test
  void createsDeletionJobAndJsonOutboxWithSafeDefaults() {
    UUID userId = UUID.randomUUID();
    UUID jobId = UUID.randomUUID();
    UUID eventId = UUID.randomUUID();
    jdbcTemplate.update(
        "INSERT INTO account_deletion_jobs (id, user_id) VALUES (?, ?)", jobId, userId);
    jdbcTemplate.update(
        """
        INSERT INTO outbox_events
            (id, aggregate_type, aggregate_id, event_type, payload)
        VALUES (?, 'ACCOUNT_DELETION', ?, 'garage.account.deletion.requested.v1', CAST(? AS JSONB))
        """,
        eventId,
        jobId,
        "{\"deletionJobId\":\"" + jobId + "\"}");

    assertThat(
            jdbcTemplate.queryForObject(
                "SELECT status FROM account_deletion_jobs WHERE id = ?", String.class, jobId))
        .isEqualTo("PENDING");
    assertThat(
            jdbcTemplate.queryForObject(
                "SELECT publish_attempts FROM outbox_events WHERE id = ?", Integer.class, eventId))
        .isZero();
    assertThat(
            jdbcTemplate.queryForObject(
                "SELECT payload ->> 'deletionJobId' FROM outbox_events WHERE id = ?",
                String.class,
                eventId))
        .isEqualTo(jobId.toString());
  }

  @Test
  void enforcesOneDeletionJobPerUserAndKnownStatuses() {
    UUID userId = UUID.randomUUID();
    jdbcTemplate.update(
        "INSERT INTO account_deletion_jobs (id, user_id) VALUES (?, ?)", UUID.randomUUID(), userId);

    assertThatThrownBy(
            () ->
                jdbcTemplate.update(
                    "INSERT INTO account_deletion_jobs (id, user_id) VALUES (?, ?)",
                    UUID.randomUUID(),
                    userId))
        .isInstanceOf(DataIntegrityViolationException.class);
    assertThatThrownBy(
            () ->
                jdbcTemplate.update(
                    "INSERT INTO account_deletion_jobs (id, user_id, status) VALUES (?, ?, 'UNKNOWN')",
                    UUID.randomUUID(),
                    UUID.randomUUID()))
        .isInstanceOf(DataIntegrityViolationException.class);
  }
}
