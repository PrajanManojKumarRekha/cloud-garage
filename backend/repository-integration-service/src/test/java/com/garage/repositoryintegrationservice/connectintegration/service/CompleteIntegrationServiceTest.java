package com.garage.repositoryintegrationservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import com.garage.repositoryintegrationservice.connectintegration.dto.CallbackRequest;
import com.garage.repositoryintegrationservice.connectintegration.repository.OAuthStateStore;
import com.garage.repositoryintegrationservice.connectintegration.repository.ProjectIntegrationStore;
import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialStore;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviderStub;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import java.net.URI;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class CompleteIntegrationServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID USER_ID = UUID.randomUUID();

  @Test
  void consumesStateExchangesCodeAndActivatesIntegration() {
    OAuthState state =
        new OAuthState(
            "state",
            PROJECT_ID,
            USER_ID,
            SourceControlProvider.GITHUB,
            Instant.now().plusSeconds(60));
    FakeStates states = new FakeStates(state);
    FakeIntegrations integrations = new FakeIntegrations();
    FakeCredentials credentials = new FakeCredentials();
    CompleteIntegrationService service = service(states, integrations, credentials);

    IntegrationResponse response =
        service.complete(PROJECT_ID, USER_ID, "github", new CallbackRequest("oauth-code", "state"));

    assertThat(response.provider()).isEqualTo("github");
    assertThat(response.status()).isEqualTo("active");
    assertThat(states.value).isNull();
    assertThat(credentials.saved.accessToken()).isEqualTo("access-token");
  }

  @Test
  void rejectsAnExpiredStateWithoutExchangingTheCode() {
    OAuthState expired =
        new OAuthState(
            "state",
            PROJECT_ID,
            USER_ID,
            SourceControlProvider.GITHUB,
            Instant.now().minusSeconds(1));
    FakeStates states = new FakeStates(expired);

    assertThatThrownBy(
            () ->
                service(states, new FakeIntegrations(), new FakeCredentials())
                    .complete(
                        PROJECT_ID, USER_ID, "github", new CallbackRequest("oauth-code", "state")))
        .isInstanceOf(InvalidRequestException.class)
        .hasMessage("Invalid or expired state");
    assertThat(states.value).isSameAs(expired);
  }

  private static CompleteIntegrationService service(
      OAuthStateStore states, ProjectIntegrationStore integrations, CredentialStore credentials) {
    return new CompleteIntegrationService(
        new ProjectAccessGuard((project, user) -> true),
        new RepositoryProviders(List.of(new StubProvider())),
        states,
        integrations,
        credentials);
  }

  private static final class FakeStates implements OAuthStateStore {
    private OAuthState value;

    private FakeStates(OAuthState value) {
      this.value = value;
    }

    @Override
    public OAuthState save(OAuthState state) {
      value = state;
      return state;
    }

    @Override
    public Optional<OAuthState> findById(String state) {
      return Optional.ofNullable(value).filter(found -> found.getState().equals(state));
    }

    @Override
    public void delete(OAuthState state) {
      value = null;
    }

    @Override
    public long deleteByExpiresAtBefore(Instant cutoff) {
      return 0;
    }
  }

  private static final class FakeIntegrations implements ProjectIntegrationStore {
    private ProjectIntegration value;

    @Override
    public Optional<ProjectIntegration> findByProjectIdAndProvider(
        UUID projectId, SourceControlProvider provider) {
      return Optional.ofNullable(value);
    }

    @Override
    public List<ProjectIntegration> findByProjectId(UUID projectId) {
      return value == null ? List.of() : List.of(value);
    }

    @Override
    public ProjectIntegration save(ProjectIntegration integration) {
      value = integration;
      return integration;
    }
  }

  private static final class FakeCredentials implements CredentialStore {
    private RepositoryCredential saved;

    @Override
    public void save(UUID integrationId, RepositoryCredential credential) {
      saved = credential;
    }

    @Override
    public Optional<RepositoryCredential> find(UUID integrationId) {
      return Optional.ofNullable(saved);
    }

    @Override
    public void delete(UUID integrationId) {
      saved = null;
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
      return new RepositoryCredential("github", "access-token", null, null);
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
