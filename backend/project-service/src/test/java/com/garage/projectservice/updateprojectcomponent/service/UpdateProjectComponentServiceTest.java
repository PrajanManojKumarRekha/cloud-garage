package com.garage.projectservice.updateprojectcomponent.service;

import static org.assertj.core.api.Assertions.assertThat;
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
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.updateprojectcomponent.dto.UpdateProjectComponentRequest;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class UpdateProjectComponentServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID COMPONENT_ID = UUID.randomUUID();
  private static final UUID REPOSITORY_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;
  @Mock private ProjectComponentCrudRepository componentRepository;
  @Mock private ProjectContextCacheInvalidator cacheInvalidator;
  @InjectMocks private UpdateProjectComponentService service;

  @Test
  void updatesSuppliedFieldsAndPreservesOmittedFields() {
    ProjectComponent component =
        new ProjectComponent(
            PROJECT_ID, null, "Orders", "Original description", "service", "Java", "/orders");
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(component));
    when(componentRepository.save(any(ProjectComponent.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));

    UpdateProjectComponentRequest request = new UpdateProjectComponentRequest();
    request.setName("  Orders API  ");

    assertThat(service.update(PROJECT_ID, COMPONENT_ID, OWNER_ID, request))
        .satisfies(
            response -> {
              assertThat(response.name()).isEqualTo("Orders API");
              assertThat(response.description()).isEqualTo("Original description");
              assertThat(response.repositoryId()).isNull();
            });
    verify(componentRepository).save(component);
  }

  @Test
  void rejectsMissingOrNonOwnedProjectBeforeComponentLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.update(
                    PROJECT_ID, COMPONENT_ID, OWNER_ID, new UpdateProjectComponentRequest()))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(componentRepository, never()).findByComponentIdAndProjectId(any(), any());
    verify(componentRepository, never()).save(any());
  }

  @Test
  void rejectsComponentNotFoundWithinProject() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.update(
                    PROJECT_ID, COMPONENT_ID, OWNER_ID, new UpdateProjectComponentRequest()))
        .isInstanceOf(ComponentNotFoundException.class);

    verify(componentRepository, never()).save(any());
  }

  @Test
  void assignsRepositoryIdWithoutLocalMetadataLookup() {
    ProjectComponent component =
        new ProjectComponent(PROJECT_ID, null, "Orders", null, "service", null, null);
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(component));
    when(componentRepository.save(any(ProjectComponent.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));

    UpdateProjectComponentRequest request = new UpdateProjectComponentRequest();
    request.setRepositoryId(REPOSITORY_ID);

    assertThat(service.update(PROJECT_ID, COMPONENT_ID, OWNER_ID, request).repositoryId())
        .isEqualTo(REPOSITORY_ID);
    verify(componentRepository).save(component);
  }

  private void givenOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MONOLITH)));
  }
}
