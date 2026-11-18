package com.garage.projectservice.updateproject.service;

import static com.garage.projectservice.support.ProjectFixtures.project;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.updateproject.dto.UpdateProjectRequest;
import com.garage.projectservice.updateproject.repository.UpdateProjectRepository;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class UpdateProjectServiceTest {

  @Mock private UpdateProjectRepository repository;

  @Mock private ProjectContextCacheInvalidator cacheInvalidator;
  @InjectMocks private UpdateProjectService service;

  private UUID projectId;
  private UUID ownerUserId;
  private Project existing;

  @BeforeEach
  void setUp() {
    projectId = UUID.randomUUID();
    ownerUserId = UUID.randomUUID();
    existing = project(projectId);
  }

  @Test
  void updatesOnlyName() {
    UpdateProjectRequest request = new UpdateProjectRequest();
    request.setName("Renamed");
    stubExistingProject();

    service.update(projectId, ownerUserId, request);

    assertThat(existing.getName()).isEqualTo("Renamed");
    assertThat(existing.getDescription()).isEqualTo("Project description");
    assertThat(existing.getArchitectureType()).isEqualTo(ArchitectureType.MONOLITH);
    verify(repository).save(existing);
  }

  @Test
  void clearsDescriptionWithoutChangingOtherFields() {
    UpdateProjectRequest request = new UpdateProjectRequest();
    request.setDescription("");
    stubExistingProject();

    service.update(projectId, ownerUserId, request);

    assertThat(existing.getName()).isEqualTo("Cloud Garage");
    assertThat(existing.getDescription()).isEmpty();
    assertThat(existing.getArchitectureType()).isEqualTo(ArchitectureType.MONOLITH);
  }

  @Test
  void updatesOnlyArchitectureType() {
    UpdateProjectRequest request = new UpdateProjectRequest();
    request.setArchitectureType("serverless");
    stubExistingProject();

    service.update(projectId, ownerUserId, request);

    assertThat(existing.getArchitectureType()).isEqualTo(ArchitectureType.SERVERLESS);
    assertThat(existing.getName()).isEqualTo("Cloud Garage");
  }

  @Test
  void updatesAllFields() {
    UpdateProjectRequest request = new UpdateProjectRequest();
    request.setName("Renamed");
    request.setDescription("Updated");
    request.setArchitectureType("hybrid");
    stubExistingProject();

    var response = service.update(projectId, ownerUserId, request);

    assertThat(response.name()).isEqualTo("Renamed");
    assertThat(response.description()).isEqualTo("Updated");
    assertThat(response.architectureType()).isEqualTo("hybrid");
  }

  @Test
  void throwsWhenProjectDoesNotExist() {
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.update(projectId, ownerUserId, new UpdateProjectRequest()))
        .isInstanceOf(ProjectNotFoundException.class)
        .hasMessageContaining(projectId.toString());
    verify(repository, never()).save(any());
  }

  @Test
  void rejectsInvalidArchitectureBeforeSaving() {
    UpdateProjectRequest request = new UpdateProjectRequest();
    request.setArchitectureType("invalid");
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(existing));

    assertThatIllegalArgumentException()
        .isThrownBy(() -> service.update(projectId, ownerUserId, request));
    verify(repository, never()).save(any());
  }

  private void stubExistingProject() {
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(existing));
    given(repository.save(existing)).willReturn(existing);
  }
}
