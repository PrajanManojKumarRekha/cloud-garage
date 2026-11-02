package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.Environment;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.domain.model.ProjectIntegration;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextCodeRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextComponentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextEnvironmentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextIntegrationRepository;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class GetProjectContextRepositoriesIT extends PostgresTestContainer {

  @Autowired private TestEntityManager entityManager;

  @Autowired private GetProjectContextCodeRepository codeRepository;

  @Autowired private GetProjectContextComponentRepository componentRepository;

  @Autowired private ComponentRelationshipCrudRepository relationshipRepository;

  @Autowired private GetProjectContextEnvironmentRepository environmentRepository;

  @Autowired private GetProjectContextIntegrationRepository integrationRepository;

  @Autowired private DatabaseTableCrudRepository databaseTableRepository;

  @Test
  void returnsRepositoriesForRequestedProjectOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    CodeRepository requested = persistRepository(project.getProjectId(), "Requested repository");
    persistRepository(otherProject.getProjectId(), "Other repository");
    entityManager.clear();

    assertThat(codeRepository.findAllByProjectId(project.getProjectId()))
        .extracting(CodeRepository::getRepositoryId)
        .containsExactly(requested.getRepositoryId());
  }

  @Test
  void returnsComponentsForRequestedProjectOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    ProjectComponent requested = persistComponent(project.getProjectId(), "Requested component");
    persistComponent(otherProject.getProjectId(), "Other component");
    entityManager.clear();

    assertThat(componentRepository.findAllByProjectId(project.getProjectId()))
        .extracting(ProjectComponent::getComponentId)
        .containsExactly(requested.getComponentId());
  }

  @Test
  void returnsRelationshipsForRequestedProjectOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    ProjectComponent requestedSource = persistComponent(project.getProjectId(), "Requested source");
    ProjectComponent requestedTarget = persistComponent(project.getProjectId(), "Requested target");
    ProjectComponent otherSource = persistComponent(otherProject.getProjectId(), "Other source");
    ProjectComponent otherTarget = persistComponent(otherProject.getProjectId(), "Other target");
    ComponentRelationship requested =
        persistRelationship(
            project.getProjectId(),
            requestedSource.getComponentId(),
            requestedTarget.getComponentId());
    persistRelationship(
        otherProject.getProjectId(), otherSource.getComponentId(), otherTarget.getComponentId());
    entityManager.clear();

    assertThat(relationshipRepository.findAllByProjectId(project.getProjectId()))
        .extracting(ComponentRelationship::getRelationshipId)
        .containsExactly(requested.getRelationshipId());
  }

  @Test
  void returnsEnvironmentsForRequestedProjectOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    Environment requested = persistEnvironment(project.getProjectId(), "Requested staging");
    persistEnvironment(otherProject.getProjectId(), "Other staging");
    entityManager.clear();

    assertThat(environmentRepository.findAllByProjectId(project.getProjectId()))
        .extracting(Environment::getEnvironmentId)
        .containsExactly(requested.getEnvironmentId());
  }

  @Test
  void returnsIntegrationsForRequestedProjectOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    ProjectIntegration requested =
        persistIntegration(project.getProjectId(), "Requested integration");
    persistIntegration(otherProject.getProjectId(), "Other integration");
    entityManager.clear();

    assertThat(integrationRepository.findAllByProjectId(project.getProjectId()))
        .extracting(ProjectIntegration::getIntegrationId)
        .containsExactly(requested.getIntegrationId());
  }

  @Test
  void returnsDatabaseTablesForRequestedComponentIdsOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    ProjectComponent requestedComponent =
        persistComponent(project.getProjectId(), "Requested database", "database");
    ProjectComponent unrequestedComponent =
        persistComponent(project.getProjectId(), "Unrequested database", "database");
    DatabaseTable requested =
        persistDatabaseTable(requestedComponent.getComponentId(), "requested_table");
    assertThat(requested.getDatabaseTableId()).isNotNull();
    persistDatabaseTable(unrequestedComponent.getComponentId(), "unrequested_table");
    entityManager.clear();

    assertThat(
            databaseTableRepository.findAllByDatabaseComponentIdIn(
                java.util.List.of(requestedComponent.getComponentId())))
        .extracting(DatabaseTable::getDatabaseTableId)
        .containsExactly(requested.getDatabaseTableId());
  }

  @Test
  void databaseTableQueriesAreScopedAndOrderedByNameThenId() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    ProjectComponent requestedComponent =
        persistComponent(project.getProjectId(), "Requested database", "database");
    ProjectComponent otherComponent =
        persistComponent(project.getProjectId(), "Other database", "database");

    DatabaseTable laterName = persistDatabaseTable(requestedComponent.getComponentId(), "zeta");
    DatabaseTable duplicateNameOne =
        persistDatabaseTable(requestedComponent.getComponentId(), "alpha");
    DatabaseTable duplicateNameTwo =
        persistDatabaseTable(requestedComponent.getComponentId(), "alpha");
    DatabaseTable otherComponentTable =
        persistDatabaseTable(otherComponent.getComponentId(), "alpha");
    entityManager.clear();

    List<DatabaseTable> listed =
        databaseTableRepository.findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(
            requestedComponent.getComponentId());

    assertThat(listed)
        .extracting(DatabaseTable::getDatabaseComponentId)
        .containsOnly(requestedComponent.getComponentId());
    assertThat(listed)
        .extracting(DatabaseTable::getTableName)
        .containsExactly("alpha", "alpha", "zeta");
    List<UUID> expectedIds =
        List.of(duplicateNameOne, duplicateNameTwo, laterName).stream()
            .sorted(
                Comparator.comparing(DatabaseTable::getTableName)
                    .thenComparing(table -> table.getDatabaseTableId().toString()))
            .map(DatabaseTable::getDatabaseTableId)
            .toList();
    assertThat(listed)
        .extracting(DatabaseTable::getDatabaseTableId)
        .containsExactlyElementsOf(expectedIds);
    assertThat(
            databaseTableRepository.findByDatabaseTableIdAndDatabaseComponentId(
                otherComponentTable.getDatabaseTableId(), requestedComponent.getComponentId()))
        .isEmpty();
  }

  private Project persistProject(UUID ownerId, String name) {
    return entityManager.persistAndFlush(
        new Project(ownerId, name, "Description", ArchitectureType.MONOLITH));
  }

  private CodeRepository persistRepository(UUID projectId, String name) {
    return entityManager.persistAndFlush(
        new CodeRepository(projectId, name, "https://github.com/garage", "github", "main"));
  }

  private ProjectComponent persistComponent(UUID projectId, String name) {
    return persistComponent(projectId, name, "service");
  }

  private ProjectComponent persistComponent(UUID projectId, String name, String componentType) {
    return entityManager.persistAndFlush(
        new ProjectComponent(
            projectId, null, name, "Description", componentType, "Java", "services/api"));
  }

  private ComponentRelationship persistRelationship(
      UUID projectId, UUID sourceComponentId, UUID targetComponentId) {
    return entityManager.persistAndFlush(
        new ComponentRelationship(projectId, sourceComponentId, targetComponentId, "DEPENDS_ON"));
  }

  private Environment persistEnvironment(UUID projectId, String name) {
    return entityManager.persistAndFlush(new Environment(projectId, name, "staging", "azure"));
  }

  private ProjectIntegration persistIntegration(UUID projectId, String name) {
    return entityManager.persistAndFlush(
        new ProjectIntegration(projectId, "logs", name, "garage-logs", "active"));
  }

  private DatabaseTable persistDatabaseTable(UUID componentId, String tableName) {
    return entityManager.persistAndFlush(
        new DatabaseTable(componentId, tableName, "public", "Description"));
  }
}
