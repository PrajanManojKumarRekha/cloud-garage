package com.garage.userservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.UUID;
import org.flywaydb.core.Flyway;
import org.flywaydb.core.api.MigrationVersion;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.test.jdbc.JdbcTestUtils;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.utility.DockerImageName;

@Testcontainers
class UserLifecycleMigrationIT {

  @Container
  private static final PostgreSQLContainer<?> POSTGRES =
      new PostgreSQLContainer<>(DockerImageName.parse("postgres:17-alpine"));

  private static JdbcTemplate jdbcTemplate;
  private static UUID legacyUserId;
  private static String migratedLegacyStatus;

  @BeforeAll
  static void migrateLegacyDatabase() {
    var dataSource =
        new DriverManagerDataSource(
            POSTGRES.getJdbcUrl(), POSTGRES.getUsername(), POSTGRES.getPassword());
    jdbcTemplate = new JdbcTemplate(dataSource);

    Flyway.configure()
        .dataSource(dataSource)
        .target(MigrationVersion.fromVersion("1"))
        .load()
        .migrate();

    legacyUserId = UUID.randomUUID();
    jdbcTemplate.update(
        """
        INSERT INTO users (id, auth0_issuer, auth0_sub, email, display_name)
        VALUES (?, ?, ?, ?, ?)
        """,
        legacyUserId,
        "https://issuer.example/",
        "auth0|legacy",
        "legacy@example.com",
        "Legacy User");

    Flyway.configure().dataSource(dataSource).load().migrate();
    migratedLegacyStatus =
        jdbcTemplate.queryForObject(
            "SELECT status FROM users WHERE id = ?", String.class, legacyUserId);
  }

  @Test
  void defaultsExistingAndNewUsersToActive() {
    assertThat(migratedLegacyStatus).isEqualTo("ACTIVE");

    UUID newUserId = UUID.randomUUID();
    jdbcTemplate.update(
        """
        INSERT INTO users (id, auth0_issuer, auth0_sub, email, display_name)
        VALUES (?, ?, ?, ?, ?)
        """,
        newUserId,
        "https://issuer.example/",
        "auth0|new",
        "new@example.com",
        "New User");

    assertThat(
            jdbcTemplate.queryForObject(
                "SELECT status FROM users WHERE id = ?", String.class, newUserId))
        .isEqualTo("ACTIVE");
    assertThat(JdbcTestUtils.countRowsInTable(jdbcTemplate, "users")).isEqualTo(2);
  }

  @Test
  void acceptsDeletingAndRejectsUnknownStatuses() {
    jdbcTemplate.update("UPDATE users SET status = 'DELETING' WHERE id = ?", legacyUserId);

    assertThat(
            jdbcTemplate.queryForObject(
                "SELECT status FROM users WHERE id = ?", String.class, legacyUserId))
        .isEqualTo("DELETING");
    assertThatThrownBy(
            () ->
                jdbcTemplate.update(
                    "UPDATE users SET status = 'UNKNOWN' WHERE id = ?", legacyUserId))
        .isInstanceOf(org.springframework.dao.DataIntegrityViolationException.class);
  }
}
