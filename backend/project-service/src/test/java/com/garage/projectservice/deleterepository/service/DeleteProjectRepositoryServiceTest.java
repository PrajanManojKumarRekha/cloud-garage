package com.garage.projectservice.deleterepository.service;

import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.deleterepository.repository.DeleteProjectRepositoryComponentRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryInUseException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class DeleteProjectRepositoryServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID REPOSITORY_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectRepositoryCrudRepository repository;

  @Mock private DeleteProjectRepositoryComponentRepository componentRepository;

  @Test
  void deletesUnreferencedRepositoryAfterOwnershipAndScopedLookup() {
    givenOwnedProject();
    CodeRepository codeRepository = repository();
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.of(codeRepository));
    when(componentRepository.existsByRepositoryId(REPOSITORY_ID)).thenReturn(false);

    new DeleteProjectRepositoryService(getProjectRepository, repository, componentRepository)
        .delete(PROJECT_ID, REPOSITORY_ID, OWNER_ID);

    verify(repository).delete(codeRepository);
  }

  @Test
  void ownershipFailureShortCircuitsAllRepositoryOperations() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                new DeleteProjectRepositoryService(
                        getProjectRepository, repository, componentRepository)
                    .delete(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(repository, never()).findByRepositoryIdAndProjectId(any(), any());
    verify(componentRepository, never()).existsByRepositoryId(any());
    verify(repository, never()).delete(any(CodeRepository.class));
  }

  @Test
  void missingRepositoryThrowsNotFound() {
    givenOwnedProject();
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                new DeleteProjectRepositoryService(
                        getProjectRepository, repository, componentRepository)
                    .delete(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .isInstanceOf(RepositoryNotFoundException.class);

    verify(componentRepository, never()).existsByRepositoryId(any());
  }

  @Test
  void referencedRepositoryReturnsConflictAndIsNotDeleted() {
    givenOwnedProject();
    CodeRepository codeRepository = repository();
    when(repository.findByRepositoryIdAndProjectId(REPOSITORY_ID, PROJECT_ID))
        .thenReturn(Optional.of(codeRepository));
    when(componentRepository.existsByRepositoryId(REPOSITORY_ID)).thenReturn(true);

    assertThatThrownBy(
            () ->
                new DeleteProjectRepositoryService(
                        getProjectRepository, repository, componentRepository)
                    .delete(PROJECT_ID, REPOSITORY_ID, OWNER_ID))
        .isInstanceOf(RepositoryInUseException.class);

    verify(repository, never()).delete(any(CodeRepository.class));
  }

  private void givenOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MONOLITH)));
  }

  private CodeRepository repository() {
    return new CodeRepository(PROJECT_ID, "API", "https://github.com/garage/api", "github", "main");
  }
}
