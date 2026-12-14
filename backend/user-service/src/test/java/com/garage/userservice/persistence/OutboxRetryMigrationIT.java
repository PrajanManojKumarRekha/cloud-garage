package com.garage.userservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.UUID;
import org.flywaydb.core.Flyway;
import org.flywaydb.core.api.MigrationVersion;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.utility.DockerImageName;

@Testcontainers
class OutboxRetryMigrationIT {

  @Container
  private static final PostgreSQLContainer<?> POSTGRES =
      new PostgreSQLContainer<>(DockerImageName.parse("postgres:17-alpine"));

  private static JdbcTemplate jdbcTemplate;

  @BeforeAll
  static void migrateFromInitialOutboxSchema() {
    var dataSource =
        new DriverManagerDataSource(
            POSTGRES.getJdbcUrl(), POSTGRES.getUsername(), POSTGRES.getPassword());
    jdbcTemplate = new JdbcTemplate(dataSource);
    Flyway.configure()
        .dataSource(dataSource)
        .target(MigrationVersion.fromVersion("3"))
        .load()
        .migrate();
    Flyway.configure().dataSource(dataSource).load().migrate();
  }

  @Test
  void addsNullableRetryMetadataWithoutChangingExistingDefaults() {
    UUID eventId = insertEvent();

    var retryMetadata =
        jdbcTemplate.queryForMap(
            """
            SELECT publish_attempts, next_attempt_at, last_error
            FROM outbox_events
            WHERE id = ?
            """,
            eventId);

    assertThat(retryMetadata.get("publish_attempts")).isEqualTo(0);
    assertThat(retryMetadata.get("next_attempt_at")).isNull();
    assertThat(retryMetadata.get("last_error")).isNull();
  }

  @Test
  void readyQueryExcludesFutureRetriesAndPublishedEvents() {
    UUID readyId = insertEvent();
    UUID futureId = insertEvent();
    UUID publishedId = insertEvent();
    jdbcTemplate.update(
        "UPDATE outbox_events SET next_attempt_at = ? WHERE id = ?",
        Timestamp.from(Instant.now().plusSeconds(60)),
        futureId);
    jdbcTemplate.update("UPDATE outbox_events SET published_at = now() WHERE id = ?", publishedId);

    var readyIds =
        jdbcTemplate.queryForList(
            """
            SELECT id FROM outbox_events
            WHERE published_at IS NULL
              AND (next_attempt_at IS NULL OR next_attempt_at <= now())
            ORDER BY created_at, id
            """,
            UUID.class);

    assertThat(readyIds).contains(readyId).doesNotContain(futureId, publishedId);
  }

  private static UUID insertEvent() {
    UUID eventId = UUID.randomUUID();
    UUID aggregateId = UUID.randomUUID();
    jdbcTemplate.update(
        """
        INSERT INTO outbox_events
            (id, aggregate_type, aggregate_id, event_type, payload)
        VALUES (?, 'ACCOUNT_DELETION', ?, 'garage.account.deletion.requested.v1', '{}'::jsonb)
        """,
        eventId,
        aggregateId);
    return eventId;
  }
}
