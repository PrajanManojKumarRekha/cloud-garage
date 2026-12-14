package com.garage.repositoryintegrationservice.integrations.credentials;

import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

/** Returns a usable credential, refreshing and re-saving it first if it is about to expire. */
@Component
public class CredentialRefresher implements CredentialProvider {

  // Refresh slightly early so a token cannot expire between this check and the API call.
  private static final Duration EXPIRY_MARGIN = Duration.ofSeconds(60);

  private final CredentialStore store;
  private final Clock clock;

  @Autowired
  public CredentialRefresher(CredentialStore store) {
    this(store, Clock.systemUTC());
  }

  CredentialRefresher(CredentialStore store, Clock clock) {
    this.store = store;
    this.clock = clock;
  }

  @Override
  public RepositoryCredential freshCredential(UUID integrationId, RepositoryProvider provider) {
    RepositoryCredential current =
        store.find(integrationId).orElseThrow(IntegrationNotFoundException::new);
    if (!expiresSoon(current)) {
      return current;
    }
    RepositoryCredential refreshed = provider.refresh(current);
    store.save(integrationId, refreshed);
    return refreshed;
  }

  private boolean expiresSoon(RepositoryCredential credential) {
    Instant expiresAt = credential.expiresAt();
    return expiresAt != null && !expiresAt.isAfter(Instant.now(clock).plus(EXPIRY_MARGIN));
  }
}
