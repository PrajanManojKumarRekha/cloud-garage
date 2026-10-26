package com.garage.projectservice.getprojectcontext.service;

import static com.garage.projectservice.support.ProjectFixtures.project;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.Environment;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.domain.model.ProjectIntegration;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextCodeRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextComponentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextDatabaseTableRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextEnvironmentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextIntegrationRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextRelationshipRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class GetProjectContextServiceTest {

  @Mock private GetProjectRepository repository;

  @Mock private GetProjectContextCodeRepository codeRepositoryRepository;

  @Mock private GetProjectContextComponentRepository componentRepository;

  @Mock private GetProjectContextRelationshipRepository relationshipRepository;

  @Mock private GetProjectContextEnvironmentRepository environmentRepository;

  @Mock private GetProjectContextIntegrationRepository integrationRepository;

  @Mock private GetProjectContextDatabaseTableRepository databaseTableRepository;

  @InjectMocks private GetProjectContextService service;

  @Test
  void returnsOwnedProjectContextWithEmptyMetadata() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());

    var response = service.get(projectId, ownerUserId);

    assertThat(response.project().id()).isEqualTo(projectId);
    assertThat(response.project().name()).isEqualTo("Cloud Garage");
    assertThat(response.project().description()).isEqualTo("Project description");
    assertThat(response.project().architectureType()).isEqualTo("monolith");
    assertThat(response.repositories()).isEmpty();
    assertThat(response.components()).isEmpty();
    assertThat(response.relationships()).isEmpty();
    assertThat(response.environments()).isEmpty();
    assertThat(response.integrations()).isEmpty();
    assertThat(response.databaseMetadata()).isEmpty();
    assertThat(response.repositories()).isNotNull();
    assertThat(response.components()).isNotNull();
    assertThat(response.relationships()).isNotNull();
    assertThat(response.environments()).isNotNull();
    assertThat(response.integrations()).isNotNull();
    assertThat(response.databaseMetadata()).isNotNull();
    verify(repository).findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId);
  }

  @Test
  void returnsOwnedProjectContextWithRepositories() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    CodeRepository codeRepository =
        new CodeRepository(projectId, "Garage", "https://github.com/garage", "github", "main");
    UUID repositoryId = UUID.randomUUID();
    ReflectionTestUtils.setField(codeRepository, "repositoryId", repositoryId);
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(codeRepository));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.repositories())
        .singleElement()
        .satisfies(
            repository -> {
              assertThat(repository.id()).isEqualTo(repositoryId);
              assertThat(repository.name()).isEqualTo("Garage");
              assertThat(repository.repositoryUrl()).isEqualTo("https://github.com/garage");
              assertThat(repository.provider()).isEqualTo("github");
              assertThat(repository.defaultBranch()).isEqualTo("main");
            });
    assertThat(response.components()).isEmpty();
    assertThat(response.relationships()).isEmpty();
    assertThat(response.environments()).isEmpty();
    assertThat(response.integrations()).isEmpty();
    assertThat(response.databaseMetadata()).isEmpty();
    verify(codeRepositoryRepository).findAllByProjectId(projectId);
  }

  @Test
  void returnsOwnedProjectContextWithComponents() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    UUID repositoryId = UUID.randomUUID();
    ProjectComponent component =
        new ProjectComponent(
            projectId,
            repositoryId,
            "Garage API",
            "Project API",
            "SERVICE",
            "Java",
            "services/api");
    UUID componentId = UUID.randomUUID();
    ReflectionTestUtils.setField(component, "componentId", componentId);
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(componentRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(component));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.components())
        .singleElement()
        .satisfies(
            actual -> {
              assertThat(actual.id()).isEqualTo(componentId);
              assertThat(actual.repositoryId()).isEqualTo(repositoryId);
              assertThat(actual.name()).isEqualTo("Garage API");
              assertThat(actual.componentType()).isEqualTo("SERVICE");
              assertThat(actual.description()).isEqualTo("Project API");
              assertThat(actual.technology()).isEqualTo("Java");
              assertThat(actual.sourcePath()).isEqualTo("services/api");
            });
    assertThat(response.relationships()).isEmpty();
    assertThat(response.environments()).isEmpty();
    assertThat(response.integrations()).isEmpty();
    assertThat(response.databaseMetadata()).isEmpty();
    verify(componentRepository).findAllByProjectId(projectId);
  }

  @Test
  void returnsOwnedProjectContextWithRelationships() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    UUID sourceComponentId = UUID.randomUUID();
    UUID targetComponentId = UUID.randomUUID();
    ComponentRelationship relationship =
        new ComponentRelationship(projectId, sourceComponentId, targetComponentId, "depends_on");
    UUID relationshipId = UUID.randomUUID();
    ReflectionTestUtils.setField(relationship, "relationshipId", relationshipId);
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(componentRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(relationshipRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(relationship));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.relationships())
        .singleElement()
        .satisfies(
            actual -> {
              assertThat(actual.id()).isEqualTo(relationshipId);
              assertThat(actual.sourceComponentId()).isEqualTo(sourceComponentId);
              assertThat(actual.targetComponentId()).isEqualTo(targetComponentId);
              assertThat(actual.relationshipType()).isEqualTo("depends_on");
            });
    assertThat(response.environments()).isEmpty();
    assertThat(response.integrations()).isEmpty();
    assertThat(response.databaseMetadata()).isEmpty();
    verify(relationshipRepository).findAllByProjectId(projectId);
  }

  @Test
  void returnsOwnedProjectContextWithEnvironments() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    Environment environment = new Environment(projectId, "Staging", "staging", "azure");
    UUID environmentId = UUID.randomUUID();
    ReflectionTestUtils.setField(environment, "environmentId", environmentId);
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(componentRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(relationshipRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(environmentRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(environment));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.environments())
        .singleElement()
        .satisfies(
            actual -> {
              assertThat(actual.id()).isEqualTo(environmentId);
              assertThat(actual.name()).isEqualTo("Staging");
              assertThat(actual.environmentType()).isEqualTo("staging");
              assertThat(actual.cloudProvider()).isEqualTo("azure");
            });
    assertThat(response.integrations()).isEmpty();
    assertThat(response.databaseMetadata()).isEmpty();
    verify(environmentRepository).findAllByProjectId(projectId);
  }

  @Test
  void returnsOwnedProjectContextWithIntegrations() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    ProjectIntegration integration =
        new ProjectIntegration(projectId, "logs", "grafana", "garage-logs", "active");
    UUID integrationId = UUID.randomUUID();
    ReflectionTestUtils.setField(integration, "integrationId", integrationId);
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(componentRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(relationshipRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(environmentRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(integrationRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(integration));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.integrations())
        .singleElement()
        .satisfies(
            actual -> {
              assertThat(actual.id()).isEqualTo(integrationId);
              assertThat(actual.integrationType()).isEqualTo("logs");
              assertThat(actual.provider()).isEqualTo("grafana");
              assertThat(actual.externalResourceId()).isEqualTo("garage-logs");
              assertThat(actual.status()).isEqualTo("active");
            });
    assertThat(response.databaseMetadata()).isEmpty();
    verify(integrationRepository).findAllByProjectId(projectId);
  }

  @Test
  void returnsOwnedProjectContextWithDatabaseMetadata() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    UUID databaseComponentId = UUID.randomUUID();
    UUID serviceComponentId = UUID.randomUUID();
    ProjectComponent databaseComponent =
        new ProjectComponent(
            projectId,
            null,
            "Garage database",
            "Database component",
            "database",
            "PostgreSQL",
            "database");
    ProjectComponent serviceComponent =
        new ProjectComponent(
            projectId, null, "Garage API", "Service component", "service", "Java", "services/api");
    ReflectionTestUtils.setField(databaseComponent, "componentId", databaseComponentId);
    ReflectionTestUtils.setField(serviceComponent, "componentId", serviceComponentId);
    DatabaseTable table =
        new DatabaseTable(databaseComponentId, "projects", "public", "Project records");
    UUID tableId = UUID.randomUUID();
    ReflectionTestUtils.setField(table, "databaseTableId", tableId);
    ReflectionTestUtils.setField(
        table, "createdAt", java.time.Instant.parse("2026-01-01T00:00:00Z"));
    ReflectionTestUtils.setField(
        table, "updatedAt", java.time.Instant.parse("2026-01-02T00:00:00Z"));
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(componentRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(databaseComponent, serviceComponent));
    given(relationshipRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(environmentRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(integrationRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(
            databaseTableRepository.findAllByDatabaseComponentIdIn(
                java.util.List.of(databaseComponentId)))
        .willReturn(java.util.List.of(table));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.databaseMetadata())
        .singleElement()
        .satisfies(
            actual -> {
              assertThat(actual.id()).isEqualTo(tableId);
              assertThat(actual.databaseComponentId()).isEqualTo(databaseComponentId);
              assertThat(actual.tableName()).isEqualTo("projects");
              assertThat(actual.schemaName()).isEqualTo("public");
              assertThat(actual.description()).isEqualTo("Project records");
              assertThat(actual.createdAt()).isEqualTo(table.getCreatedAt());
              assertThat(actual.updatedAt()).isEqualTo(table.getUpdatedAt());
              assertThat(actual.columns()).isEmpty();
              assertThat(actual.foreignKeys()).isEmpty();
              assertThat(actual.indexes()).isEmpty();
            });
    verify(databaseTableRepository)
        .findAllByDatabaseComponentIdIn(java.util.List.of(databaseComponentId));
  }

  @Test
  void doesNotQueryDatabaseTablesWhenNoDatabaseComponentExists() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    ProjectComponent serviceComponent =
        new ProjectComponent(
            projectId, null, "Garage API", "Service component", "service", "Java", "services/api");
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(componentRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(serviceComponent));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.databaseMetadata()).isEmpty();
    verify(databaseTableRepository, never())
        .findAllByDatabaseComponentIdIn(org.mockito.ArgumentMatchers.any());
  }

  @Test
  void throwsWhenProjectDoesNotExistOrBelongToOwner() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(projectId, ownerUserId))
        .isInstanceOf(ProjectNotFoundException.class)
        .hasMessageContaining(projectId.toString());
    verify(repository).findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId);
    verify(codeRepositoryRepository, never()).findAllByProjectId(projectId);
    verify(componentRepository, never()).findAllByProjectId(projectId);
    verify(relationshipRepository, never()).findAllByProjectId(projectId);
    verify(environmentRepository, never()).findAllByProjectId(projectId);
    verify(integrationRepository, never()).findAllByProjectId(projectId);
    verify(databaseTableRepository, never())
        .findAllByDatabaseComponentIdIn(org.mockito.ArgumentMatchers.any());
  }
}
