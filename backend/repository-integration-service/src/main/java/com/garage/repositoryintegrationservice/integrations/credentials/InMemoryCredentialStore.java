package com.garage.repositoryintegrationservice.integrations.credentials;

import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/** Keeps credentials in memory for local development and tests. Lost on restart. */
@Component
@ConditionalOnProperty(name = "garage.credentials.store", havingValue = "in-memory")
public class InMemoryCredentialStore implements CredentialStore {

  private final Map<UUID, RepositoryCredential> credentials = new ConcurrentHashMap<>();

  @Override
  public void save(UUID integrationId, RepositoryCredential credential) {
    credentials.put(integrationId, credential);
  }

  @Override
  public Optional<RepositoryCredential> find(UUID integrationId) {
    return Optional.ofNullable(credentials.get(integrationId));
  }

  @Override
  public void delete(UUID integrationId) {
    credentials.remove(integrationId);
  }
}
