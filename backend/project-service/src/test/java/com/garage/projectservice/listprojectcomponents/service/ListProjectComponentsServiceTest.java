package com.garage.projectservice.listprojectcomponents.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class ListProjectComponentsServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;
  @Mock private ProjectComponentCrudRepository componentRepository;
  @InjectMocks private ListProjectComponentsService service;

  @Test
  void listsOwnedProjectComponentsInRepositoryOrder() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new com.garage.projectservice.domain.model.Project(
                    OWNER_ID,
                    "Garage",
                    "Description",
                    com.garage.projectservice.domain.model.ArchitectureType.MONOLITH)));
    ProjectComponent first =
        new ProjectComponent(PROJECT_ID, null, "API", null, "service", "Java", null);
    ProjectComponent second =
        new ProjectComponent(PROJECT_ID, null, "Web", null, "frontend", "React", null);
    when(componentRepository.findAllByProjectIdOrderByNameAscComponentIdAsc(PROJECT_ID))
        .thenReturn(List.of(first, second));

    assertThat(service.list(PROJECT_ID, OWNER_ID)).extracting("name").containsExactly("API", "Web");
    verify(componentRepository).findAllByProjectIdOrderByNameAscComponentIdAsc(PROJECT_ID);
  }

  @Test
  void returnsEmptyListWhenProjectHasNoComponents() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new com.garage.projectservice.domain.model.Project(
                    OWNER_ID,
                    "Garage",
                    "Description",
                    com.garage.projectservice.domain.model.ArchitectureType.MONOLITH)));
    when(componentRepository.findAllByProjectIdOrderByNameAscComponentIdAsc(PROJECT_ID))
        .thenReturn(List.of());

    assertThat(service.list(PROJECT_ID, OWNER_ID)).isEmpty();
  }

  @Test
  void rejectsMissingOrNonOwnedProjectBeforeListing() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.list(PROJECT_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);
    verify(componentRepository, never()).findAllByProjectIdOrderByNameAscComponentIdAsc(any());
  }
}
