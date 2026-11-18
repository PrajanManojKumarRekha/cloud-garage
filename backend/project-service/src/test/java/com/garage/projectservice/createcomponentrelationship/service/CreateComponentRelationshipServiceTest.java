package com.garage.projectservice.createcomponentrelationship.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.ComponentRelationshipResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.createcomponentrelationship.dto.CreateComponentRelationshipRequest;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ComponentRelationshipAlreadyExistsException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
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
class CreateComponentRelationshipServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID SOURCE_ID = UUID.randomUUID();
  private static final UUID TARGET_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;
  @Mock private ProjectComponentCrudRepository componentRepository;
  @Mock private ComponentRelationshipCrudRepository relationshipRepository;

  @Mock private ProjectContextCacheInvalidator cacheInvalidator;
  @InjectMocks private CreateComponentRelationshipService service;

  @Test
  void createsRelationshipWithGeneratedIdAfterOwnershipAndComponentChecks() {
    givenOwnedProject();
    givenComponentsInProject();
    givenSaveAssignsId();

    ComponentRelationshipResponse response =
        service.create(PROJECT_ID, OWNER_ID, request(SOURCE_ID, TARGET_ID, "CALLS"));

    ArgumentCaptor<ComponentRelationship> captor =
        ArgumentCaptor.forClass(ComponentRelationship.class);
    verify(relationshipRepository).save(captor.capture());
    ComponentRelationship saved = captor.getValue();
    assertThat(saved.getProjectId()).isEqualTo(PROJECT_ID);
    assertThat(saved.getSourceComponentId()).isEqualTo(SOURCE_ID);
    assertThat(saved.getTargetComponentId()).isEqualTo(TARGET_ID);
    assertThat(saved.getRelationshipType()).isEqualTo("CALLS");
    assertThat(response.id()).isNotNull().isEqualTo(saved.getRelationshipId());
    assertThat(response.sourceComponentId()).isEqualTo(SOURCE_ID);
    assertThat(response.targetComponentId()).isEqualTo(TARGET_ID);
    assertThat(response.relationshipType()).isEqualTo("CALLS");
  }

  @Test
  void allowsDifferentRelationshipTypesToTheSameTarget() {
    givenOwnedProject();
    givenComponentsInProject();
    givenSaveAssignsId();

    ComponentRelationshipResponse calls =
        service.create(PROJECT_ID, OWNER_ID, request(SOURCE_ID, TARGET_ID, "CALLS"));
    ComponentRelationshipResponse readsFrom =
        service.create(PROJECT_ID, OWNER_ID, request(SOURCE_ID, TARGET_ID, "READS_FROM"));

    assertThat(List.of(calls.relationshipType(), readsFrom.relationshipType()))
        .containsExactly("CALLS", "READS_FROM");
    assertThat(calls.id()).isNotEqualTo(readsFrom.id());
    verify(relationshipRepository, times(2)).save(any(ComponentRelationship.class));
  }

  @Test
  void rejectsExactDuplicateRelationship() {
    givenOwnedProject();
    givenComponentsInProject();
    when(relationshipRepository
            .existsByProjectIdAndSourceComponentIdAndTargetComponentIdAndRelationshipType(
                PROJECT_ID, SOURCE_ID, TARGET_ID, "DEPENDS_ON"))
        .thenReturn(true);

    assertThatThrownBy(
            () -> service.create(PROJECT_ID, OWNER_ID, request(SOURCE_ID, TARGET_ID, "DEPENDS_ON")))
        .isInstanceOf(ComponentRelationshipAlreadyExistsException.class);

    verify(relationshipRepository, never()).save(any());
  }

  @Test
  void rejectsUnknownSourceComponent() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(SOURCE_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () -> service.create(PROJECT_ID, OWNER_ID, request(SOURCE_ID, TARGET_ID, "CALLS")))
        .isInstanceOf(ComponentNotFoundException.class)
        .hasMessageContaining(SOURCE_ID.toString());

    verify(relationshipRepository, never()).save(any());
  }

  @Test
  void rejectsTargetComponentThatBelongsToAnotherProject() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(SOURCE_ID, PROJECT_ID))
        .thenReturn(Optional.of(component()));
    // The lookup is scoped by project, so a component from another project is not found.
    when(componentRepository.findByComponentIdAndProjectId(TARGET_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () -> service.create(PROJECT_ID, OWNER_ID, request(SOURCE_ID, TARGET_ID, "CALLS")))
        .isInstanceOf(ComponentNotFoundException.class)
        .hasMessageContaining(TARGET_ID.toString());

    verify(relationshipRepository, never()).save(any());
  }

  @Test
  void rejectsProjectNotOwnedByCallerBeforeAnyComponentLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () -> service.create(PROJECT_ID, OWNER_ID, request(SOURCE_ID, TARGET_ID, "CALLS")))
        .isInstanceOf(ProjectNotFoundException.class);

    verifyNoInteractions(componentRepository, relationshipRepository);
  }

  @Test
  void rejectsSelfRelationship() {
    givenOwnedProject();

    assertThatThrownBy(
            () -> service.create(PROJECT_ID, OWNER_ID, request(SOURCE_ID, SOURCE_ID, "CALLS")))
        .isInstanceOf(InvalidRequestException.class);

    verifyNoInteractions(componentRepository, relationshipRepository);
  }

  private void givenOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
  }

  private void givenComponentsInProject() {
    when(componentRepository.findByComponentIdAndProjectId(SOURCE_ID, PROJECT_ID))
        .thenReturn(Optional.of(component()));
    when(componentRepository.findByComponentIdAndProjectId(TARGET_ID, PROJECT_ID))
        .thenReturn(Optional.of(component()));
  }

  private void givenSaveAssignsId() {
    when(relationshipRepository.save(any(ComponentRelationship.class)))
        .thenAnswer(
            invocation -> {
              ComponentRelationship relationship = invocation.getArgument(0);
              ReflectionTestUtils.setField(relationship, "relationshipId", UUID.randomUUID());
              return relationship;
            });
  }

  private static CreateComponentRelationshipRequest request(
      UUID sourceComponentId, UUID targetComponentId, String relationshipType) {
    return new CreateComponentRelationshipRequest(
        sourceComponentId, targetComponentId, relationshipType);
  }

  private static ProjectComponent component() {
    return new ProjectComponent(PROJECT_ID, null, "Orders", null, "service", null, null);
  }
}
