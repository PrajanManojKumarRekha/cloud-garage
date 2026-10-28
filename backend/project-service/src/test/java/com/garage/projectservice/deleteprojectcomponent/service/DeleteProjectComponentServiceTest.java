package com.garage.projectservice.deleteprojectcomponent.service;

import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.persistence.repository.ComponentEnvironmentCrudRepository;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentInUseException;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class DeleteProjectComponentServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID COMPONENT_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;
  @Mock private ProjectComponentCrudRepository componentRepository;
  @Mock private ComponentRelationshipCrudRepository relationshipRepository;
  @Mock private DatabaseTableCrudRepository databaseTableRepository;
  @Mock private ComponentEnvironmentCrudRepository componentEnvironmentRepository;

  @Test
  void deletesUnreferencedComponentAfterOwnershipAndScopedLookup() {
    givenOwnedProject();
    ProjectComponent component = component();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(component));
    givenNoReferences();

    service().delete(PROJECT_ID, COMPONENT_ID, OWNER_ID);

    verify(componentRepository).delete(component);
  }

  @Test
  void ownershipFailureShortCircuitsComponentAndReferenceLookups() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service().delete(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(componentRepository, never()).findByComponentIdAndProjectId(any(), any());
    verify(relationshipRepository, never()).existsByProjectIdAndSourceComponentId(any(), any());
    verify(relationshipRepository, never()).existsByProjectIdAndTargetComponentId(any(), any());
    verify(databaseTableRepository, never()).existsByDatabaseComponentId(any());
    verify(componentEnvironmentRepository, never()).existsByComponentId(any());
    verify(componentRepository, never()).delete(any(ProjectComponent.class));
  }

  @Test
  void missingComponentThrowsNotFoundBeforeReferenceChecks() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service().delete(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ComponentNotFoundException.class);

    verify(relationshipRepository, never()).existsByProjectIdAndSourceComponentId(any(), any());
    verify(relationshipRepository, never()).existsByProjectIdAndTargetComponentId(any(), any());
    verify(databaseTableRepository, never()).existsByDatabaseComponentId(any());
    verify(componentEnvironmentRepository, never()).existsByComponentId(any());
    verify(componentRepository, never()).delete(any(ProjectComponent.class));
  }

  @Test
  void referencedRelationshipReturnsConflictWithoutDeleting() {
    givenOwnedComponent();
    when(relationshipRepository.existsByProjectIdAndSourceComponentId(PROJECT_ID, COMPONENT_ID))
        .thenReturn(true);

    assertThatThrownBy(() -> service().delete(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ComponentInUseException.class);

    verify(databaseTableRepository, never()).existsByDatabaseComponentId(any());
    verify(componentRepository, never()).delete(any(ProjectComponent.class));
  }

  @Test
  void componentUsedAsRelationshipTargetReturnsConflictWithoutDeleting() {
    givenOwnedComponent();
    when(relationshipRepository.existsByProjectIdAndSourceComponentId(PROJECT_ID, COMPONENT_ID))
        .thenReturn(false);
    when(relationshipRepository.existsByProjectIdAndTargetComponentId(PROJECT_ID, COMPONENT_ID))
        .thenReturn(true);

    assertThatThrownBy(() -> service().delete(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ComponentInUseException.class);

    verify(databaseTableRepository, never()).existsByDatabaseComponentId(any());
    verify(componentRepository, never()).delete(any(ProjectComponent.class));
  }

  @Test
  void referencedDatabaseMetadataReturnsConflictWithoutDeleting() {
    givenOwnedComponent();
    givenNoRelationships();
    when(databaseTableRepository.existsByDatabaseComponentId(COMPONENT_ID)).thenReturn(true);

    assertThatThrownBy(() -> service().delete(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ComponentInUseException.class);

    verify(componentEnvironmentRepository, never()).existsByComponentId(any());
    verify(componentRepository, never()).delete(any(ProjectComponent.class));
  }

  @Test
  void referencedEnvironmentAssignmentReturnsConflictWithoutDeleting() {
    givenOwnedComponent();
    givenNoRelationships();
    when(databaseTableRepository.existsByDatabaseComponentId(COMPONENT_ID)).thenReturn(false);
    when(componentEnvironmentRepository.existsByComponentId(COMPONENT_ID)).thenReturn(true);

    assertThatThrownBy(() -> service().delete(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ComponentInUseException.class);

    verify(componentRepository, never()).delete(any(ProjectComponent.class));
  }

  private DeleteProjectComponentService service() {
    return new DeleteProjectComponentService(
        getProjectRepository,
        componentRepository,
        relationshipRepository,
        databaseTableRepository,
        componentEnvironmentRepository);
  }

  private void givenOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MONOLITH)));
  }

  private void givenOwnedComponent() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(component()));
  }

  private void givenNoReferences() {
    givenNoRelationships();
    when(databaseTableRepository.existsByDatabaseComponentId(COMPONENT_ID)).thenReturn(false);
    when(componentEnvironmentRepository.existsByComponentId(COMPONENT_ID)).thenReturn(false);
  }

  private void givenNoRelationships() {
    when(relationshipRepository.existsByProjectIdAndSourceComponentId(PROJECT_ID, COMPONENT_ID))
        .thenReturn(false);
    when(relationshipRepository.existsByProjectIdAndTargetComponentId(PROJECT_ID, COMPONENT_ID))
        .thenReturn(false);
  }

  private ProjectComponent component() {
    return new ProjectComponent(PROJECT_ID, null, "Orders", null, "service", null, null);
  }
}
