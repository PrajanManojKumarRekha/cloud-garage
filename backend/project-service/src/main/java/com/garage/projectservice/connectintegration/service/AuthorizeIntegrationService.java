package com.garage.projectservice.connectintegration.service;

import com.garage.projectservice.api.dto.AuthorizationUrlResponse;
import com.garage.projectservice.connectintegration.repository.OAuthStateRepository;
import com.garage.projectservice.domain.model.OAuthState;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthorizeIntegrationService {

  private static final Duration STATE_LIFETIME = Duration.ofMinutes(10);
  private static final SecureRandom RANDOM = new SecureRandom();

  private final ProjectAccessGuard projectAccess;
  private final RepositoryProviders providers;
  private final OAuthStateRepository states;

  public AuthorizeIntegrationService(
      ProjectAccessGuard projectAccess,
      RepositoryProviders providers,
      OAuthStateRepository states) {
    this.projectAccess = projectAccess;
    this.providers = providers;
    this.states = states;
  }

  @Transactional
  public AuthorizationUrlResponse authorize(UUID projectId, UUID ownerUserId, String providerName) {
    projectAccess.requireOwned(projectId, ownerUserId);
    RepositoryProvider provider = providers.get(providerName);
    Instant now = Instant.now();
    states.deleteByExpiresAtBefore(now);

    String state = newState();
    states.save(
        new OAuthState(state, projectId, ownerUserId, provider.name(), now.plus(STATE_LIFETIME)));
    return AuthorizationUrlResponse.from(provider.authorizationUrl(state));
  }

  // 32 random bytes from a cryptographic generator: impossible to guess.
  private static String newState() {
    byte[] bytes = new byte[32];
    RANDOM.nextBytes(bytes);
    return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
  }
}
