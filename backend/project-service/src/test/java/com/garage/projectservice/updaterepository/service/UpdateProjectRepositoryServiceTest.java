package com.garage.projectservice.updaterepository.service;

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
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import com.garage.projectservice.updaterepository.dto.UpdateRepositoryRequest;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class UpdateProjectRepositoryServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID REPOSITORY_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectRepositoryCrudRepository repository;

  @Test
  void updatesOnlySuppliedFieldsAndPreservesProvider() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MONOLITH)));
    CodeRepository current =
        new CodeRepository(PROJECT_ID, "API", "https://github.com/garage/api", "github", "main");
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.of(current));
    when(repository.save(any(CodeRepository.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));
    UpdateRepositoryRequest request = new UpdateRepositoryRequest();
    request.setName(" Renamed API ");

    var response =
        new UpdateProjectRepositoryService(getProjectRepository, repository)
            .update(PROJECT_ID, REPOSITORY_ID, OWNER_ID, request);

    ArgumentCaptor<CodeRepository> captor = ArgumentCaptor.forClass(CodeRepository.class);
    verify(repository).save(captor.capture());
    CodeRepository saved = captor.getValue();
    assertThat(saved.getName()).isEqualTo("Renamed API");
    assertThat(saved.getRepositoryUrl()).isEqualTo("https://github.com/garage/api");
    assertThat(saved.getDefaultBranch()).isEqualTo("main");
    assertThat(saved.getProvider()).isEqualTo("github");
    assertThat(response.name()).isEqualTo("Renamed API");
    assertThat(response.provider()).isEqualTo("github");
  }

  @Test
  void updatesMultipleSuppliedFields() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MONOLITH)));
    CodeRepository current =
        new CodeRepository(PROJECT_ID, "API", "https://github.com/garage/api", "github", "main");
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.of(current));
    when(repository.save(any(CodeRepository.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));
    UpdateRepositoryRequest request = new UpdateRepositoryRequest();
    request.setRepositoryUrl(" https://github.com/garage/new-api ");
    request.setDefaultBranch(" develop ");

    new UpdateProjectRepositoryService(getProjectRepository, repository)
        .update(PROJECT_ID, REPOSITORY_ID, OWNER_ID, request);

    assertThat(current.getName()).isEqualTo("API");
    assertThat(current.getRepositoryUrl()).isEqualTo("https://github.com/garage/new-api");
    assertThat(current.getDefaultBranch()).isEqualTo("develop");
  }

  @Test
  void ownershipFailureShortCircuitsRepositoryLookupAndSave() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                new UpdateProjectRepositoryService(getProjectRepository, repository)
                    .update(PROJECT_ID, REPOSITORY_ID, OWNER_ID, new UpdateRepositoryRequest()))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(repository, never()).findByRepositoryIdAndProjectId(any(), any());
    verify(repository, never()).save(any());
  }

  @Test
  void missingRepositoryUsesProjectScopedNotFoundBehavior() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MONOLITH)));
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                new UpdateProjectRepositoryService(getProjectRepository, repository)
                    .update(PROJECT_ID, REPOSITORY_ID, OWNER_ID, new UpdateRepositoryRequest()))
        .isInstanceOf(RepositoryNotFoundException.class);

    verify(repository, never()).save(any());
  }
}
