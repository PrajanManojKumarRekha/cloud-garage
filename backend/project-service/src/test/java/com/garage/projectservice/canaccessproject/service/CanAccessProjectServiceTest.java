package com.garage.projectservice.canaccessproject.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.canaccessproject.repository.CanAccessProjectRepository;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class CanAccessProjectServiceTest {

  @Mock private CanAccessProjectRepository projects;

  @InjectMocks private CanAccessProjectService service;

  @Test
  void grantsAccessWhenProjectBelongsToUser() {
    UUID projectId = UUID.randomUUID();
    UUID userId = UUID.randomUUID();
    given(projects.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, userId))
        .willReturn(true);

    var response = service.canAccess(projectId, userId);

    assertThat(response.canAccess()).isTrue();
    verify(projects).existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, userId);
  }

  @Test
  void deniesAccessWhenProjectMissingOrOwnedBySomeoneElse() {
    UUID projectId = UUID.randomUUID();
    UUID userId = UUID.randomUUID();
    given(projects.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, userId))
        .willReturn(false);

    assertThat(service.canAccess(projectId, userId).canAccess()).isFalse();
  }
}
