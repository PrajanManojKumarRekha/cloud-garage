package com.garage.repositoryintegrationservice.listrepositories.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.projects.ProjectAccessClient;
import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse.LinkedRepository;
import com.garage.repositoryintegrationservice.persistence.repository.CodeRepositoryCrudRepository;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class ListRepositoriesServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();

  @Mock private ProjectAccessClient projectAccess;
  @Mock private CodeRepositoryCrudRepository repositories;
  @InjectMocks private ListRepositoriesService service;

  @Test
  void listsTheProjectsRepositoriesWithLowerCaseProviders() {
    UUID repositoryId = UUID.randomUUID();
    CodeRepository repository =
        new CodeRepository(
            PROJECT_ID,
            SourceControlProvider.BITBUCKET,
            "app",
            "https://bitbucket.org/ws/app",
            "main");
    ReflectionTestUtils.setField(repository, "repositoryId", repositoryId);
    when(repositories.findAllByProjectIdOrderByCreatedAtAscRepositoryIdAsc(PROJECT_ID))
        .thenReturn(List.of(repository));

    assertThat(service.list(PROJECT_ID, OWNER_ID).repositories())
        .containsExactly(
            new LinkedRepository(
                repositoryId, "app", "https://bitbucket.org/ws/app", "bitbucket", "main"));
  }

  @Test
  void answersAnEmptyListForAProjectWithNoLinkedRepository() {
    when(repositories.findAllByProjectIdOrderByCreatedAtAscRepositoryIdAsc(PROJECT_ID))
        .thenReturn(List.of());

    assertThat(service.list(PROJECT_ID, OWNER_ID).repositories()).isEmpty();
  }

  @Test
  void checksOwnershipBeforeReadingAnything() {
    doThrow(new ProjectNotFoundException()).when(projectAccess).requireOwned(PROJECT_ID, OWNER_ID);

    assertThatThrownBy(() -> service.list(PROJECT_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);
    verifyNoInteractions(repositories);
  }
}
