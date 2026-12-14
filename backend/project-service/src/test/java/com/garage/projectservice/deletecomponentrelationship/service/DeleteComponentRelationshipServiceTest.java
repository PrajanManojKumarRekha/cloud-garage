package com.garage.projectservice.deletecomponentrelationship.service;

import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentRelationshipNotFoundException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class DeleteComponentRelationshipServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID RELATIONSHIP_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;
  @Mock private ComponentRelationshipCrudRepository relationshipRepository;

  @Mock private ProjectContextCacheInvalidator cacheInvalidator;
  @InjectMocks private DeleteComponentRelationshipService service;

  @Test
  void deletesRelationshipScopedToOwnedProject() {
    givenOwnedProject();
    ComponentRelationship relationship =
        new ComponentRelationship(PROJECT_ID, UUID.randomUUID(), UUID.randomUUID(), "CALLS");
    when(relationshipRepository.findByRelationshipIdAndProjectId(RELATIONSHIP_ID, PROJECT_ID))
        .thenReturn(Optional.of(relationship));

    service.delete(PROJECT_ID, RELATIONSHIP_ID, OWNER_ID);

    verify(relationshipRepository).delete(relationship);
  }

  @Test
  void rejectsProjectNotOwnedByCaller() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.delete(PROJECT_ID, RELATIONSHIP_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);

    verifyNoInteractions(relationshipRepository);
  }

  @Test
  void rejectsRelationshipOutsideTheProject() {
    givenOwnedProject();
    when(relationshipRepository.findByRelationshipIdAndProjectId(RELATIONSHIP_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.delete(PROJECT_ID, RELATIONSHIP_ID, OWNER_ID))
        .isInstanceOf(ComponentRelationshipNotFoundException.class);

    verify(relationshipRepository, never()).delete(any(ComponentRelationship.class));
  }

  private void givenOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MONOLITH)));
  }
}
