package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.api.dto.AuthorizationUrlResponse;
import com.garage.repositoryintegrationservice.connectintegration.repository.OAuthStateStore;
import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthorizeIntegrationService implements AuthorizationStarter {

  private static final Duration STATE_LIFETIME = Duration.ofMinutes(10);
  private static final SecureRandom RANDOM = new SecureRandom();

  private final ProjectAccessGuard projectAccess;
  private final RepositoryProviders providers;
  private final OAuthStateStore states;

  public AuthorizeIntegrationService(
      ProjectAccessGuard projectAccess, RepositoryProviders providers, OAuthStateStore states) {
    this.projectAccess = projectAccess;
    this.providers = providers;
    this.states = states;
  }

  @Override
  @Transactional
  public AuthorizationUrlResponse authorize(UUID projectId, UUID ownerUserId, String providerName) {
    projectAccess.requireOwned(projectId, ownerUserId);
    RepositoryProvider provider = providers.get(providerName);
    SourceControlProvider providerType = SourceControlProvider.fromValue(provider.name());
    Instant now = Instant.now();
    states.deleteByExpiresAtBefore(now);

    String state = newState();
    states.save(
        new OAuthState(state, projectId, ownerUserId, providerType, now.plus(STATE_LIFETIME)));
    return AuthorizationUrlResponse.from(provider.authorizationUrl(state));
  }

  private static String newState() {
    byte[] bytes = new byte[32];
    RANDOM.nextBytes(bytes);
    return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
  }
}
