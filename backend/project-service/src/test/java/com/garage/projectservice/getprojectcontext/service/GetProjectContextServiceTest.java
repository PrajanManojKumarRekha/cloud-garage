package com.garage.projectservice.getprojectcontext.service;

import static com.garage.projectservice.support.ProjectFixtures.project;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextCodeRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class GetProjectContextServiceTest {

  @Mock private GetProjectRepository repository;

  @Mock private GetProjectContextCodeRepository codeRepositoryRepository;

  @InjectMocks private GetProjectContextService service;

  @Test
  void returnsOwnedProjectContextWithEmptyMetadata() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId)).willReturn(java.util.List.of());

    var response = service.get(projectId, ownerUserId);

    assertThat(response.project().id()).isEqualTo(projectId);
    assertThat(response.project().name()).isEqualTo("Cloud Garage");
    assertThat(response.project().description()).isEqualTo("Project description");
    assertThat(response.project().architectureType()).isEqualTo("monolith");
    assertThat(response.repositories()).isEmpty();
    assertThat(response.components()).isEmpty();
    assertThat(response.relationships()).isEmpty();
    assertThat(response.environments()).isEmpty();
    assertThat(response.integrations()).isEmpty();
    assertThat(response.databaseMetadata()).isEmpty();
    assertThat(response.repositories()).isNotNull();
    assertThat(response.components()).isNotNull();
    assertThat(response.relationships()).isNotNull();
    assertThat(response.environments()).isNotNull();
    assertThat(response.integrations()).isNotNull();
    assertThat(response.databaseMetadata()).isNotNull();
    verify(repository).findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId);
  }

  @Test
  void returnsOwnedProjectContextWithRepositories() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    CodeRepository codeRepository =
        new CodeRepository(projectId, "Garage", "https://github.com/garage", "github", "main");
    UUID repositoryId = UUID.randomUUID();
    ReflectionTestUtils.setField(codeRepository, "repositoryId", repositoryId);
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));
    given(codeRepositoryRepository.findAllByProjectId(projectId))
        .willReturn(java.util.List.of(codeRepository));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.repositories())
        .singleElement()
        .satisfies(
            repository -> {
              assertThat(repository.id()).isEqualTo(repositoryId);
              assertThat(repository.name()).isEqualTo("Garage");
              assertThat(repository.repositoryUrl()).isEqualTo("https://github.com/garage");
              assertThat(repository.provider()).isEqualTo("github");
              assertThat(repository.defaultBranch()).isEqualTo("main");
            });
    assertThat(response.components()).isEmpty();
    assertThat(response.relationships()).isEmpty();
    assertThat(response.environments()).isEmpty();
    assertThat(response.integrations()).isEmpty();
    assertThat(response.databaseMetadata()).isEmpty();
    verify(codeRepositoryRepository).findAllByProjectId(projectId);
  }

  @Test
  void throwsWhenProjectDoesNotExistOrBelongToOwner() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(projectId, ownerUserId))
        .isInstanceOf(ProjectNotFoundException.class)
        .hasMessageContaining(projectId.toString());
    verify(repository).findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId);
    verify(codeRepositoryRepository, never()).findAllByProjectId(projectId);
  }
}
