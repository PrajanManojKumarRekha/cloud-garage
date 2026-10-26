package com.garage.projectservice.createcomponent.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.createcomponent.dto.CreateProjectComponentRequest;
import com.garage.projectservice.createcomponent.repository.CreateProjectComponentRepository;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InOrder;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class CreateProjectComponentServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID REPOSITORY_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectRepositoryCrudRepository projectRepositoryCrudRepository;

  @Mock private CreateProjectComponentRepository componentRepository;

  @InjectMocks private CreateProjectComponentService service;

  @Test
  void createsComponentAfterVerifyingProjectAndRepositoryOwnership() {
    Project project =
        new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES);
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.of(project));
    when(projectRepositoryCrudRepository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(
            Optional.of(
                new com.garage.projectservice.domain.model.CodeRepository(
                    PROJECT_ID, "API", "https://github.com/garage/api", "github", "main")));
    when(componentRepository.save(any(ProjectComponent.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));

    ProjectComponentResponse response =
        service.create(
            PROJECT_ID,
            OWNER_ID,
            new CreateProjectComponentRequest(
                REPOSITORY_ID, " Orders ", "service", " Order component ", " Java ", " /orders "));

    InOrder order =
        inOrder(getProjectRepository, projectRepositoryCrudRepository, componentRepository);
    order
        .verify(getProjectRepository)
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID);
    order
        .verify(projectRepositoryCrudRepository)
        .findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID);
    ArgumentCaptor<ProjectComponent> componentCaptor =
        ArgumentCaptor.forClass(ProjectComponent.class);
    order.verify(componentRepository).save(componentCaptor.capture());
    ProjectComponent saved = componentCaptor.getValue();
    assertThat(saved.getProjectId()).isEqualTo(PROJECT_ID);
    assertThat(saved.getRepositoryId()).isEqualTo(REPOSITORY_ID);
    assertThat(saved.getName()).isEqualTo("Orders");
    assertThat(saved.getComponentType()).isEqualTo("service");
    assertThat(saved.getTechnology()).isEqualTo("Java");
    assertThat(response.name()).isEqualTo("Orders");
  }

  @Test
  void createsComponentWithoutRepository() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    when(componentRepository.save(any(ProjectComponent.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));

    ProjectComponentResponse response =
        service.create(
            PROJECT_ID,
            OWNER_ID,
            new CreateProjectComponentRequest(null, "Orders", "service", null, null, null));

    assertThat(response.repositoryId()).isNull();
    verify(projectRepositoryCrudRepository, never()).findByRepositoryIdAndProjectId(any(), any());
    verify(componentRepository).save(any(ProjectComponent.class));
  }

  @Test
  void rejectsMissingOrNonOwnedProjectBeforeRepositoryLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.create(
                    PROJECT_ID,
                    OWNER_ID,
                    new CreateProjectComponentRequest(
                        REPOSITORY_ID, "Orders", "service", null, null, null)))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(projectRepositoryCrudRepository, never()).findByRepositoryIdAndProjectId(any(), any());
    verify(componentRepository, never()).save(any());
  }

  @Test
  void rejectsRepositoryFromAnotherProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    when(projectRepositoryCrudRepository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.create(
                    PROJECT_ID,
                    OWNER_ID,
                    new CreateProjectComponentRequest(
                        REPOSITORY_ID, "Orders", "service", null, null, null)))
        .isInstanceOf(RepositoryNotFoundException.class);

    verify(componentRepository, never()).save(any());
  }
}
