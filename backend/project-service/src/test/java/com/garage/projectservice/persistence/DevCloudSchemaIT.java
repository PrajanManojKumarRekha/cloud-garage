package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.createproject.repository.CreateProjectRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;

@DataJpaTest
@ActiveProfiles("dev-cloud")
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class DevCloudSchemaIT extends PostgresTestContainer {

  private static final String SCHEMA = "project_service";

  @Autowired private CreateProjectRepository repository;

  @Autowired private JdbcTemplate jdbcTemplate;

  @Test
  void flywayCreatesTablesAndHistoryInProjectServiceSchema() {
    List<String> tables =
        jdbcTemplate.queryForList(
            "select table_name from information_schema.tables where table_schema = ?",
            String.class,
            SCHEMA);

    assertThat(tables)
        .contains(
            "flyway_schema_history",
            "projects",
            "project_components",
            "environments",
            "component_relationships",
            "component_environments",
            "database_tables");
    assertThat(tables).doesNotContain("code_repositories", "project_integrations", "oauth_states");
    assertThat(
            jdbcTemplate.queryForObject(
                "select count(*) from project_service.flyway_schema_history where not success",
                Integer.class))
        .isZero();
  }

  @Test
  void repositoryWritesToProjectServiceSchema() {
    UUID ownerId = UUID.fromString("11111111-1111-1111-1111-111111111111");
    Project saved =
        repository.saveAndFlush(
            new Project(ownerId, "Cloud", "Description", ArchitectureType.MONOLITH));

    UUID storedOwner =
        jdbcTemplate.queryForObject(
            "select owner_user_id from project_service.projects where project_id = ?",
            UUID.class,
            saved.getProjectId());

    assertThat(storedOwner).isEqualTo(ownerId);
    assertThat(repository.findById(saved.getProjectId())).isPresent();
  }
}
