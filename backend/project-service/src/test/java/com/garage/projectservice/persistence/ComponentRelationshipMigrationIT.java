package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.projectservice.support.PostgresTestContainer;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import org.flywaydb.core.Flyway;
import org.flywaydb.core.api.FlywayException;
import org.junit.jupiter.api.Test;

class ComponentRelationshipMigrationIT extends PostgresTestContainer {

  @Test
  void upperCasesMappableLegacyTypesAndAllowsSeveralTypesPerComponentPair() throws SQLException {
    String schema = "relationship_migration_mappable";
    flyway(schema, "4").migrate();
    seedLegacyRelationships(schema, "depends_on", "publishes_to");

    flyway(schema, "5").migrate();

    assertThat(relationshipTypes(schema)).containsExactlyInAnyOrder("DEPENDS_ON", "PUBLISHES_TO");
  }

  @Test
  void refusesToRewriteLegacyTypesWithoutAnEquivalent() throws SQLException {
    String schema = "relationship_migration_blocked";
    flyway(schema, "4").migrate();
    seedLegacyRelationships(schema, "http", "depends_on");

    assertThatThrownBy(() -> flyway(schema, "5").migrate())
        .isInstanceOf(FlywayException.class)
        .hasMessageContaining("http, grpc or other");

    assertThat(relationshipTypes(schema)).containsExactlyInAnyOrder("http", "depends_on");
  }

  private static Flyway flyway(String schema, String target) {
    return Flyway.configure()
        .dataSource(POSTGRES.getJdbcUrl(), POSTGRES.getUsername(), POSTGRES.getPassword())
        .schemas(schema)
        .defaultSchema(schema)
        .locations("classpath:db/migration")
        .target(target)
        .load();
  }

  private static void seedLegacyRelationships(String schema, String firstType, String secondType)
      throws SQLException {
    try (Connection connection = connection();
        Statement statement = connection.createStatement()) {
      statement.execute("set search_path to " + schema);
      statement.execute(
          "insert into projects (project_id, owner_user_id, name)"
              + " values ('00000000-0000-0000-0000-000000000001',"
              + " '00000000-0000-0000-0000-000000000002', 'Garage')");
      statement.execute(
          "insert into project_components (component_id, project_id, name, component_type) values"
              + " ('00000000-0000-0000-0000-000000000011',"
              + " '00000000-0000-0000-0000-000000000001', 'Orders', 'service'),"
              + " ('00000000-0000-0000-0000-000000000012',"
              + " '00000000-0000-0000-0000-000000000001', 'Payments', 'service')");
      statement.execute(
          "insert into component_relationships"
              + " (project_id, source_component_id, target_component_id, relationship_type) values"
              + " ('00000000-0000-0000-0000-000000000001',"
              + " '00000000-0000-0000-0000-000000000011',"
              + " '00000000-0000-0000-0000-000000000012', '"
              + firstType
              + "'),"
              + " ('00000000-0000-0000-0000-000000000001',"
              + " '00000000-0000-0000-0000-000000000011',"
              + " '00000000-0000-0000-0000-000000000012', '"
              + secondType
              + "')");
    }
  }

  private static List<String> relationshipTypes(String schema) throws SQLException {
    List<String> types = new ArrayList<>();
    try (Connection connection = connection();
        Statement statement = connection.createStatement();
        ResultSet rows =
            statement.executeQuery(
                "select relationship_type from " + schema + ".component_relationships")) {
      while (rows.next()) {
        types.add(rows.getString(1));
      }
    }
    return types;
  }

  private static Connection connection() throws SQLException {
    return DriverManager.getConnection(
        POSTGRES.getJdbcUrl(), POSTGRES.getUsername(), POSTGRES.getPassword());
  }
}
