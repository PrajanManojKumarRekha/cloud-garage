package com.garage.projectservice.getprojectdetails.service;

import static com.garage.projectservice.support.ProjectFixtures.project;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextComponentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextDatabaseTableRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextRelationshipRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class GetProjectDetailsServiceTest {

  @Mock private GetProjectRepository repository;

  @Mock private GetProjectContextComponentRepository componentRepository;

  @Mock private GetProjectContextRelationshipRepository relationshipRepository;

  @Mock private GetProjectContextDatabaseTableRepository databaseTableRepository;

  @InjectMocks private GetProjectDetailsService service;

  @Test
  void returnsOwnedProjectDetailsWithMappedData() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    UUID databaseComponentId = UUID.randomUUID();
    UUID applicationComponentId = UUID.randomUUID();
    UUID relationshipId = UUID.randomUUID();
    UUID tableId = UUID.randomUUID();
    ProjectComponent databaseComponent =
        component(projectId, databaseComponentId, "Database", "database");
    ProjectComponent applicationComponent =
        component(projectId, applicationComponentId, "Application", "service");
    ComponentRelationship relationship =
        new ComponentRelationship(
            projectId, applicationComponentId, databaseComponentId, "depends_on");
    ReflectionTestUtils.setField(relationship, "relationshipId", relationshipId);
    DatabaseTable table = new DatabaseTable(databaseComponentId, "users", "public", "User records");
    ReflectionTestUtils.setField(table, "databaseTableId", tableId);
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(componentRepository.findAllByProjectId(projectId))
        .willReturn(List.of(databaseComponent, applicationComponent));
    given(relationshipRepository.findAllByProjectId(projectId)).willReturn(List.of(relationship));
    given(databaseTableRepository.findAllByDatabaseComponentIdIn(List.of(databaseComponentId)))
        .willReturn(List.of(table));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.project().id()).isEqualTo(projectId);
    assertThat(response.project().name()).isEqualTo("Cloud Garage");
    assertThat(response.project().description()).isEqualTo("Project description");
    assertThat(response.project().architectureType()).isEqualTo("monolith");
    assertThat(response.components()).hasSize(2);
    assertThat(response.relationships())
        .singleElement()
        .satisfies(
            actual -> {
              assertThat(actual.id()).isEqualTo(relationshipId);
              assertThat(actual.sourceComponentId()).isEqualTo(applicationComponentId);
              assertThat(actual.targetComponentId()).isEqualTo(databaseComponentId);
            });
    assertThat(response.databaseMetadata())
        .singleElement()
        .satisfies(
            actual -> {
              assertThat(actual.id()).isEqualTo(tableId);
              assertThat(actual.tableName()).isEqualTo("users");
              assertThat(actual.columns()).isEmpty();
              assertThat(actual.foreignKeys()).isEmpty();
              assertThat(actual.indexes()).isEmpty();
            });
  }

  @Test
  void passesOnlyDatabaseComponentIdsToDatabaseTableRepository() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    UUID databaseComponentId = UUID.randomUUID();
    UUID serviceComponentId = UUID.randomUUID();
    ProjectComponent databaseComponent =
        component(projectId, databaseComponentId, "Database", "database");
    ProjectComponent serviceComponent =
        component(projectId, serviceComponentId, "Service", "service");
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(componentRepository.findAllByProjectId(projectId))
        .willReturn(List.of(databaseComponent, serviceComponent));
    given(relationshipRepository.findAllByProjectId(projectId)).willReturn(List.of());
    given(databaseTableRepository.findAllByDatabaseComponentIdIn(List.of(databaseComponentId)))
        .willReturn(List.of());

    service.get(projectId, ownerUserId);

    ArgumentCaptor<List<UUID>> ids = ArgumentCaptor.forClass(List.class);
    verify(databaseTableRepository).findAllByDatabaseComponentIdIn(ids.capture());
    assertThat(ids.getValue()).containsExactly(databaseComponentId);
  }

  @Test
  void doesNotQueryDatabaseTablesWhenThereAreNoDatabaseComponents() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    ProjectComponent serviceComponent =
        component(projectId, UUID.randomUUID(), "Service", "service");
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(componentRepository.findAllByProjectId(projectId)).willReturn(List.of(serviceComponent));
    given(relationshipRepository.findAllByProjectId(projectId)).willReturn(List.of());

    var response = service.get(projectId, ownerUserId);

    assertThat(response.databaseMetadata()).isEmpty();
    verify(databaseTableRepository, never())
        .findAllByDatabaseComponentIdIn(org.mockito.ArgumentMatchers.any());
  }

  @Test
  void doesNotQueryChildRepositoriesWhenProjectIsNotOwned() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(projectId, ownerUserId))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(componentRepository, never()).findAllByProjectId(projectId);
    verify(relationshipRepository, never()).findAllByProjectId(projectId);
    verify(databaseTableRepository, never())
        .findAllByDatabaseComponentIdIn(org.mockito.ArgumentMatchers.any());
  }

  private static ProjectComponent component(
      UUID projectId, UUID componentId, String name, String type) {
    ProjectComponent component =
        new ProjectComponent(projectId, null, name, null, type, null, null);
    ReflectionTestUtils.setField(component, "componentId", componentId);
    return component;
  }
}
