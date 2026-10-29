package com.garage.projectservice.createrepository.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.RepositoryResponse;
import com.garage.projectservice.createrepository.dto.CreateRepositoryRequest;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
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
class CreateProjectRepositoryServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectRepositoryCrudRepository repository;

  @InjectMocks private CreateProjectRepositoryService service;

  @Test
  void createsRepositoryAfterVerifyingProjectOwnership() {
    Project project =
        new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES);
    CreateRepositoryRequest request =
        new CreateRepositoryRequest(
            " API ", " https://github.com/garage/api ", " GITHUB ", " main ");
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.of(project));
    when(repository.save(any(CodeRepository.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));

    RepositoryResponse response = service.create(PROJECT_ID, OWNER_ID, request);

    InOrder order = inOrder(getProjectRepository, repository);
    order
        .verify(getProjectRepository)
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID);
    ArgumentCaptor<CodeRepository> repositoryCaptor = ArgumentCaptor.forClass(CodeRepository.class);
    order.verify(repository).save(repositoryCaptor.capture());
    CodeRepository saved = repositoryCaptor.getValue();
    assertThat(saved.getProjectId()).isEqualTo(PROJECT_ID);
    assertThat(saved.getName()).isEqualTo("API");
    assertThat(saved.getRepositoryUrl()).isEqualTo("https://github.com/garage/api");
    assertThat(saved.getProvider()).isEqualTo("github");
    assertThat(saved.getDefaultBranch()).isEqualTo("main");
    assertThat(response.name()).isEqualTo("API");
    assertThat(response.provider()).isEqualTo("github");
  }

  @Test
  void defaultsMissingBranchToMain() {
    Project project =
        new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES);
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.of(project));
    when(repository.save(any(CodeRepository.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));

    service.create(
        PROJECT_ID,
        OWNER_ID,
        new CreateRepositoryRequest("API", "https://github.com/garage/api", "github", null));

    ArgumentCaptor<CodeRepository> repositoryCaptor = ArgumentCaptor.forClass(CodeRepository.class);
    verify(repository).save(repositoryCaptor.capture());
    assertThat(repositoryCaptor.getValue().getDefaultBranch()).isEqualTo("main");
  }

  @Test
  void rejectsMissingOrNonOwnedProjectBeforeSaving() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.create(
                    PROJECT_ID,
                    OWNER_ID,
                    new CreateRepositoryRequest(
                        "API", "https://github.com/garage/api", "github", "main")))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(repository, never()).save(any());
  }
}
