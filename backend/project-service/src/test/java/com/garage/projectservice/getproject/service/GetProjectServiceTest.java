package com.garage.projectservice.getproject.service;

import static com.garage.projectservice.support.ProjectFixtures.project;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class GetProjectServiceTest {

  @Mock private GetProjectRepository repository;

  @InjectMocks private GetProjectService service;

  @Test
  void returnsActiveProject() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.of(project(projectId)));

    var response = service.get(projectId, ownerUserId);

    assertThat(response.id()).isEqualTo(projectId);
    assertThat(response.name()).isEqualTo("Cloud Garage");
    verify(repository).findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId);
  }

  @Test
  void throwsWhenProjectDoesNotExist() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    given(repository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(projectId, ownerUserId))
        .isInstanceOf(ProjectNotFoundException.class)
        .hasMessageContaining(projectId.toString());
    verify(repository).findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId);
  }
}
