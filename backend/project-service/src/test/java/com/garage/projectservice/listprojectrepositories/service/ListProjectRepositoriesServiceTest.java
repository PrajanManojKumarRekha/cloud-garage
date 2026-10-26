package com.garage.projectservice.listprojectrepositories.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InOrder;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class ListProjectRepositoriesServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectRepositoryCrudRepository repository;

  @InjectMocks private ListProjectRepositoriesService service;

  @Test
  void listsOwnedProjectRepositoriesInRepositoryOrder() {
    Project project =
        new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES);
    CodeRepository first =
        new CodeRepository(PROJECT_ID, "API", "https://github.com/garage/api", "github", "main");
    CodeRepository second =
        new CodeRepository(PROJECT_ID, "Web", "https://github.com/garage/web", "github", "main");
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.of(project));
    when(repository.findAllByProjectIdOrderByNameAscRepositoryIdAsc(PROJECT_ID))
        .thenReturn(List.of(first, second));

    var responses = service.list(PROJECT_ID, OWNER_ID);

    InOrder order = inOrder(getProjectRepository, repository);
    order
        .verify(getProjectRepository)
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID);
    order.verify(repository).findAllByProjectIdOrderByNameAscRepositoryIdAsc(PROJECT_ID);
    assertThat(responses).extracting("name").containsExactly("API", "Web");
    assertThat(responses)
        .extracting("repositoryUrl")
        .containsExactly("https://github.com/garage/api", "https://github.com/garage/web");
  }

  @Test
  void returnsEmptyListWhenOwnedProjectHasNoRepositories() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    when(repository.findAllByProjectIdOrderByNameAscRepositoryIdAsc(PROJECT_ID))
        .thenReturn(List.of());

    assertThat(service.list(PROJECT_ID, OWNER_ID)).isEmpty();
  }

  @Test
  void rejectsMissingOrNonOwnedProjectBeforeQueryingRepositories() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.list(PROJECT_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(repository, never()).findAllByProjectIdOrderByNameAscRepositoryIdAsc(any());
  }
}
