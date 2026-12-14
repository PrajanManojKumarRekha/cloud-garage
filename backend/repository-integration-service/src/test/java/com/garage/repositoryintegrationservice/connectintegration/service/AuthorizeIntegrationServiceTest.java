package com.garage.repositoryintegrationservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.repositoryintegrationservice.api.dto.AuthorizationUrlResponse;
import com.garage.repositoryintegrationservice.connectintegration.repository.OAuthStateStore;
import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviderStub;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import java.net.URI;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class AuthorizeIntegrationServiceTest {

  @Test
  void savesAOneTimeStateAndReturnsTheProviderUrl() {
    UUID projectId = UUID.randomUUID();
    UUID userId = UUID.randomUUID();
    CapturingStateStore states = new CapturingStateStore();
    ProjectAccessGuard access = new ProjectAccessGuard((project, user) -> true);
    AuthorizeIntegrationService service =
        new AuthorizeIntegrationService(
            access, new RepositoryProviders(List.of(new StubProvider())), states);

    AuthorizationUrlResponse response = service.authorize(projectId, userId, "github");

    assertThat(states.saved.matches(projectId, userId, states.saved.getProvider())).isTrue();
    assertThat(states.saved.getState()).hasSize(43);
    assertThat(states.saved.isExpired(Instant.now())).isFalse();
    assertThat(states.expiredStatesWereDeleted).isTrue();
    assertThat(response.authorizationUrl()).endsWith("state=" + states.saved.getState());
  }

  private static final class CapturingStateStore implements OAuthStateStore {
    private OAuthState saved;
    private boolean expiredStatesWereDeleted;

    @Override
    public OAuthState save(OAuthState state) {
      saved = state;
      return state;
    }

    @Override
    public Optional<OAuthState> findById(String state) {
      return Optional.ofNullable(saved);
    }

    @Override
    public void delete(OAuthState state) {
      saved = null;
    }

    @Override
    public long deleteByExpiresAtBefore(Instant cutoff) {
      expiredStatesWereDeleted = true;
      return 0;
    }
  }

  private static final class StubProvider extends RepositoryProviderStub {
    @Override
    public String name() {
      return "github";
    }

    @Override
    public URI authorizationUrl(String state) {
      return URI.create("https://github.com/login/oauth/authorize?state=" + state);
    }

    @Override
    public RepositoryCredential exchangeCode(String code) {
      throw new UnsupportedOperationException();
    }

    @Override
    public RepositoryCredential refresh(RepositoryCredential credential) {
      throw new UnsupportedOperationException();
    }

    @Override
    public RemoteRepository fetchRepository(
        RepositoryCredential credential, String owner, String repo) {
      throw new UnsupportedOperationException();
    }
  }
}
