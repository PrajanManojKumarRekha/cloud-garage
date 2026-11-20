package com.garage.repositoryintegrationservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import com.garage.repositoryintegrationservice.connectintegration.repository.ProjectIntegrationStore;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class ListIntegrationsServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID USER_ID = UUID.randomUUID();

  @Test
  void listsEveryIntegrationForTheProject() {
    ProjectIntegration github = new ProjectIntegration(PROJECT_ID, SourceControlProvider.GITHUB);
    ProjectIntegration bitbucket =
        new ProjectIntegration(PROJECT_ID, SourceControlProvider.BITBUCKET);
    bitbucket.deactivate();
    ProjectIntegrationStore store = new FixedStore(List.of(github, bitbucket));
    ListIntegrationsService service =
        new ListIntegrationsService(new ProjectAccessGuard((project, user) -> true), store);

    List<IntegrationResponse> response = service.list(PROJECT_ID, USER_ID);

    assertThat(response)
        .extracting(IntegrationResponse::provider)
        .containsExactly("github", "bitbucket");
    assertThat(response)
        .extracting(IntegrationResponse::status)
        .containsExactly("active", "inactive");
  }

  @Test
  void checksProjectAccessBeforeReadingIntegrations() {
    ProjectIntegrationStore store = new FixedStore(List.of());
    ListIntegrationsService service =
        new ListIntegrationsService(new ProjectAccessGuard((project, user) -> false), store);

    assertThatThrownBy(() -> service.list(PROJECT_ID, USER_ID))
        .isInstanceOf(ProjectNotFoundException.class);
    assertThat(((FixedStore) store).wasRead).isFalse();
  }

  private static final class FixedStore implements ProjectIntegrationStore {
    private final List<ProjectIntegration> values;
    private boolean wasRead;

    private FixedStore(List<ProjectIntegration> values) {
      this.values = values;
    }

    @Override
    public Optional<ProjectIntegration> findByProjectIdAndProvider(
        UUID projectId, SourceControlProvider provider) {
      return values.stream().filter(value -> value.getProvider() == provider).findFirst();
    }

    @Override
    public List<ProjectIntegration> findByProjectId(UUID projectId) {
      wasRead = true;
      return values;
    }

    @Override
    public ProjectIntegration save(ProjectIntegration integration) {
      throw new UnsupportedOperationException();
    }
  }
}
