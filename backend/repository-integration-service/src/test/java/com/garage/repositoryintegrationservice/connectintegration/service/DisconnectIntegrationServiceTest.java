package com.garage.repositoryintegrationservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.repositoryintegrationservice.connectintegration.repository.ProjectIntegrationStore;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialStore;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviderStub;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import java.net.URI;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class DisconnectIntegrationServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID USER_ID = UUID.randomUUID();

  @Test
  void removesTheCredentialAndMarksTheIntegrationInactive() {
    ProjectIntegration integration =
        new ProjectIntegration(PROJECT_ID, SourceControlProvider.GITHUB);
    FakeIntegrationStore integrations = new FakeIntegrationStore(integration);
    RecordingCredentialStore credentials = new RecordingCredentialStore();
    DisconnectIntegrationService service = service(integrations, credentials);

    service.disconnect(PROJECT_ID, USER_ID, "github");

    assertThat(credentials.deleted).isTrue();
    assertThat(integration.isActive()).isFalse();
    assertThat(integrations.saved).isSameAs(integration);
  }

  @Test
  void rejectsAnIntegrationThatDoesNotExist() {
    RecordingCredentialStore credentials = new RecordingCredentialStore();
    DisconnectIntegrationService service = service(new FakeIntegrationStore(null), credentials);

    assertThatThrownBy(() -> service.disconnect(PROJECT_ID, USER_ID, "github"))
        .isInstanceOf(IntegrationNotFoundException.class);
    assertThat(credentials.deleted).isFalse();
  }

  private static DisconnectIntegrationService service(
      ProjectIntegrationStore integrations, CredentialStore credentials) {
    return new DisconnectIntegrationService(
        new ProjectAccessGuard((project, user) -> true),
        new RepositoryProviders(List.of(new StubProvider())),
        integrations,
        credentials);
  }

  private static final class FakeIntegrationStore implements ProjectIntegrationStore {
    private final ProjectIntegration value;
    private ProjectIntegration saved;

    private FakeIntegrationStore(ProjectIntegration value) {
      this.value = value;
    }

    @Override
    public Optional<ProjectIntegration> findByProjectIdAndProvider(
        UUID projectId, SourceControlProvider provider) {
      return Optional.ofNullable(value);
    }

    @Override
    public List<ProjectIntegration> findByProjectId(UUID projectId) {
      return Optional.ofNullable(value).map(List::of).orElseGet(List::of);
    }

    @Override
    public ProjectIntegration save(ProjectIntegration integration) {
      saved = integration;
      return integration;
    }
  }

  private static final class RecordingCredentialStore implements CredentialStore {
    private boolean deleted;

    @Override
    public void save(UUID integrationId, RepositoryCredential credential) {}

    @Override
    public Optional<RepositoryCredential> find(UUID integrationId) {
      return Optional.empty();
    }

    @Override
    public void delete(UUID integrationId) {
      deleted = true;
    }
  }

  private static final class StubProvider extends RepositoryProviderStub {
    @Override
    public String name() {
      return "github";
    }

    @Override
    public URI authorizationUrl(String state) {
      throw new UnsupportedOperationException();
    }

    @Override
    public RepositoryCredential exchangeCode(String code) {
      throw new UnsupportedOperationException();
    }

    @Override
    public RepositoryCredential refresh(RepositoryCredential credential) {
      return credential;
    }

    @Override
    public RemoteRepository fetchRepository(
        RepositoryCredential credential, String owner, String repo) {
      throw new UnsupportedOperationException();
    }
  }
}
