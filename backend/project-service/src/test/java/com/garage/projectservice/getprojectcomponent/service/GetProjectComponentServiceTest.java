package com.garage.projectservice.getprojectcomponent.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class GetProjectComponentServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID COMPONENT_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;
  @Mock private ProjectComponentCrudRepository componentRepository;
  @InjectMocks private GetProjectComponentService service;

  @Test
  void getsComponentScopedToOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new com.garage.projectservice.domain.model.Project(
                    OWNER_ID,
                    "Garage",
                    "Description",
                    com.garage.projectservice.domain.model.ArchitectureType.MONOLITH)));
    ProjectComponent component =
        new ProjectComponent(PROJECT_ID, null, "API", "Description", "service", "Java", "/api");
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(component));

    assertThat(service.get(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .extracting("name", "componentType", "technology")
        .containsExactly("API", "service", "Java");
  }

  @Test
  void rejectsMissingProjectBeforeComponentLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);
    verify(componentRepository, never()).findByComponentIdAndProjectId(any(), any());
  }

  @Test
  void rejectsMissingOrWrongProjectComponent() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new com.garage.projectservice.domain.model.Project(
                    OWNER_ID,
                    "Garage",
                    "Description",
                    com.garage.projectservice.domain.model.ArchitectureType.MONOLITH)));
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ComponentNotFoundException.class);
  }
}
