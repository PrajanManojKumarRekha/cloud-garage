package com.garage.projectservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.IntegrationResponse;
import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import com.garage.projectservice.domain.model.ProjectIntegration;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class ListIntegrationsServiceTest {

  private final UUID projectId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();

  @Mock private ProjectAccessGuard projectAccess;
  @Mock private ProjectIntegrationRepository integrations;
  @InjectMocks private ListIntegrationsService service;

  @Test
  void listsEveryIntegrationOfTheProject() {
    when(integrations.findByProjectId(projectId))
        .thenReturn(
            List.of(
                new ProjectIntegration(projectId, "source_control", "github", null, "active"),
                new ProjectIntegration(
                    projectId, "source_control", "bitbucket", null, "inactive")));

    List<IntegrationResponse> response = service.list(projectId, ownerId);

    assertThat(response)
        .extracting(IntegrationResponse::provider)
        .containsExactly("github", "bitbucket");
    assertThat(response)
        .extracting(IntegrationResponse::status)
        .containsExactly("active", "inactive");
  }

  @Test
  void hidesProjectsTheUserDoesNotOwn() {
    doThrow(new ProjectNotFoundException(projectId))
        .when(projectAccess)
        .requireOwned(projectId, ownerId);

    assertThatThrownBy(() -> service.list(projectId, ownerId))
        .isInstanceOf(ProjectNotFoundException.class);
    verifyNoInteractions(integrations);
  }
}
