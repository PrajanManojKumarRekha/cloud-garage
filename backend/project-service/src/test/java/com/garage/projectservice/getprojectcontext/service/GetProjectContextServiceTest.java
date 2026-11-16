package com.garage.projectservice.getprojectcontext.service;

import static com.garage.projectservice.support.ProjectFixtures.project;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.Environment;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.metrics.ProjectContextMetrics;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextComponentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextEnvironmentRepository;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Supplier;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class GetProjectContextServiceTest {

  @Mock private GetProjectRepository repository;

  @Mock private GetProjectContextComponentRepository componentRepository;

  @Mock private ComponentRelationshipCrudRepository relationshipRepository;

  @Mock private GetProjectContextEnvironmentRepository environmentRepository;

  @Mock private DatabaseTableCrudRepository databaseTableRepository;

  @Mock private ProjectContextMetrics metrics;

  @InjectMocks private GetProjectContextService service;

  @BeforeEach
  void metricsPassThrough() {
    lenient().when(metrics.recordGet(any())).thenAnswer(invocation -> invokeSupplier(invocation.getArgument(0)));
    lenient()
        .when(metrics.recordProjectLookup(any()))
        .thenAnswer(invocation -> invokeSupplier(invocation.getArgument(0)));
    lenient()
        .when(metrics.recordComponents(any()))
        .thenAnswer(invocation -> invokeSupplier(invocation.getArgument(0)));
    lenient()
        .when(metrics.recordRelationships(any()))
        .thenAnswer(invocation -> invokeSupplier(invocation.getArgument(0)));
    lenient()
        .when(metrics.recordEnvironments(any()))
        .thenAnswer(invocation -> invokeSupplier(invocation.getArgument(0)));
    lenient()
        .when(metrics.recordDatabaseTables(any()))
        .thenAnswer(invocation -> invokeSupplier(invocation.getArgument(0)));
  }

  private static Object invokeSupplier(Object argument) {
    return ((Supplier<?>) argument).get();
  }

  @Test
  void returnsOwnedProjectContextWithEmptyMetadata() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.project().id()).isEqualTo(projectId);
    assertThat(response.components()).isEmpty();
    assertThat(response.relationships()).isEmpty();
    assertThat(response.environments()).isEmpty();
    assertThat(response.databaseMetadata()).isEmpty();
    verify(repository).findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId);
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
            });
    verify(componentRepository).findAllByProjectId(projectId);
  }

  @Test
  void returnsOwnedProjectContextWithDatabaseMetadata() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    UUID databaseComponentId = UUID.randomUUID();
    ProjectComponent databaseComponent =
        new ProjectComponent(
            projectId,
            null,
            "Garage database",
            "Database component",
            "database",
            "PostgreSQL",
            "database");
    ReflectionTestUtils.setField(databaseComponent, "componentId", databaseComponentId);
    DatabaseTable table =
        new DatabaseTable(databaseComponentId, "projects", "public", "Project records");
    UUID tableId = UUID.randomUUID();
    ReflectionTestUtils.setField(table, "databaseTableId", tableId);
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(componentRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(databaseComponent));
    given(relationshipRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(environmentRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(
            databaseTableRepository.findAllByDatabaseComponentIdIn(
                java.util.List.of(databaseComponentId)))
        .willReturn(java.util.List.of(table));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.databaseMetadata()).hasSize(1);
    verify(databaseTableRepository)
        .findAllByDatabaseComponentIdIn(java.util.List.of(databaseComponentId));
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
    verify(componentRepository, never()).findAllByProjectId(projectId);
  }

  @Test
  void returnsOwnedProjectContextWithRelationshipsAndEnvironments() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    ComponentRelationship relationship =
        new ComponentRelationship(projectId, UUID.randomUUID(), UUID.randomUUID(), "depends_on");
    Environment environment = new Environment(projectId, "Staging", "staging", "azure");
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(componentRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());
    given(relationshipRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(relationship));
    given(environmentRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(environment));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.relationships()).hasSize(1);
    assertThat(response.environments()).hasSize(1);
  }
}
