package com.garage.projectservice.getprojectrepository.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class GetProjectRepositoryServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OTHER_PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID REPOSITORY_ID = UUID.randomUUID();

  @Mock
  private com.garage.projectservice.getproject.repository.GetProjectRepository getProjectRepository;

  @Mock private ProjectRepositoryCrudRepository repository;

  @Test
  void getsRepositoryScopedToOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    CodeRepository codeRepository = org.mockito.Mockito.mock(CodeRepository.class);
    when(codeRepository.getRepositoryId()).thenReturn(REPOSITORY_ID);
    when(codeRepository.getName()).thenReturn("API");
    when(codeRepository.getRepositoryUrl()).thenReturn("https://github.com/garage/api");
    when(codeRepository.getProvider()).thenReturn("github");
    when(codeRepository.getDefaultBranch()).thenReturn("main");
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.of(codeRepository));

    var response =
        new GetProjectRepositoryService(getProjectRepository, repository)
            .get(PROJECT_ID, REPOSITORY_ID, OWNER_ID);

    assertThat(response.id()).isEqualTo(REPOSITORY_ID);
    assertThat(response.name()).isEqualTo("API");
    assertThat(response.provider()).isEqualTo("github");
  }

  @Test
  void rejectsMissingOrNonOwnedProjectBeforeRepositoryLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                new GetProjectRepositoryService(getProjectRepository, repository)
                    .get(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(repository, never()).findByRepositoryIdAndProjectId(any(), any());
  }

  @Test
  void rejectsMissingRepository() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                new GetProjectRepositoryService(getProjectRepository, repository)
                    .get(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .isInstanceOf(RepositoryNotFoundException.class);
  }

  @Test
  void treatsRepositoryFromAnotherProjectAsNotFound() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                new GetProjectRepositoryService(getProjectRepository, repository)
                    .get(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .isInstanceOf(RepositoryNotFoundException.class);

    verify(repository).findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID);
  }
}
