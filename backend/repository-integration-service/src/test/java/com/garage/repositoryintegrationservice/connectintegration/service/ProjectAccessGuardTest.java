package com.garage.repositoryintegrationservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class ProjectAccessGuardTest {

  private static final UUID PROJECT_ID = UUID.fromString("10000000-0000-0000-0000-000000000001");
  private static final UUID USER_ID = UUID.fromString("20000000-0000-0000-0000-000000000002");

  @Test
  void permitsAnOwner() {
    ProjectAccessGuard guard = new ProjectAccessGuard((projectId, userId) -> true);

    assertThatCode(() -> guard.requireOwned(PROJECT_ID, USER_ID)).doesNotThrowAnyException();
  }

  @Test
  void hidesAProjectTheUserCannotAccess() {
    ProjectAccessGuard guard = new ProjectAccessGuard((projectId, userId) -> false);

    assertThatThrownBy(() -> guard.requireOwned(PROJECT_ID, USER_ID))
        .isInstanceOf(ProjectNotFoundException.class);
  }
}
