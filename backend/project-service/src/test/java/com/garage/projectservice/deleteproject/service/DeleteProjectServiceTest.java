package com.garage.projectservice.deleteproject.service;

import static com.garage.projectservice.support.ProjectFixtures.project;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.deleteproject.repository.DeleteProjectRepository;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class DeleteProjectServiceTest {

  @Mock private DeleteProjectRepository repository;

  @InjectMocks private DeleteProjectService service;

  @Test
  void softDeletesActiveProject() {
    UUID projectId = UUID.randomUUID();
    Project project = project(projectId);
    given(repository.findByProjectIdAndDeletedAtIsNull(projectId)).willReturn(Optional.of(project));

    service.delete(projectId);

    assertThat(project.getDeletedAt()).isNotNull();
    verify(repository).findByProjectIdAndDeletedAtIsNull(projectId);
    verify(repository).save(project);
  }

  @Test
  void throwsWhenProjectDoesNotExist() {
    UUID projectId = UUID.randomUUID();
    given(repository.findByProjectIdAndDeletedAtIsNull(projectId)).willReturn(Optional.empty());

    assertThatThrownBy(() -> service.delete(projectId))
        .isInstanceOf(ProjectNotFoundException.class)
        .hasMessageContaining(projectId.toString());
    verify(repository, never()).save(any());
  }
}
