package com.garage.projectservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import com.garage.projectservice.connectintegration.repository.IntegrationProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class ProjectAccessGuardTest {

  private final UUID projectId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();
  private final IntegrationProjectRepository projects = mock(IntegrationProjectRepository.class);
  private final ProjectAccessGuard guard = new ProjectAccessGuard(projects);

  @Test
  void allowsTheOwner() {
    when(projects.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerId))
        .thenReturn(true);

    assertThatCode(() -> guard.requireOwned(projectId, ownerId)).doesNotThrowAnyException();
  }

  @Test
  void hidesProjectsTheUserDoesNotOwn() {
    when(projects.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerId))
        .thenReturn(false);

    assertThatThrownBy(() -> guard.requireOwned(projectId, ownerId))
        .isInstanceOf(ProjectNotFoundException.class);
  }
}
