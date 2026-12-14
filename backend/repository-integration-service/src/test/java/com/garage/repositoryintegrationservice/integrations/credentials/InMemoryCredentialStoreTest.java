package com.garage.repositoryintegrationservice.integrations.credentials;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;
import org.junit.jupiter.api.Test;

class InMemoryCredentialStoreTest {

  private final CredentialStore store = new InMemoryCredentialStore();
  private final UUID integrationId = UUID.randomUUID();
  private final RepositoryCredential credential =
      new RepositoryCredential("github", "access-1", null, null);

  @Test
  void findsWhatWasSaved() {
    store.save(integrationId, credential);

    assertThat(store.find(integrationId)).contains(credential);
  }

  @Test
  void returnsEmptyForAnUnknownIntegration() {
    assertThat(store.find(UUID.randomUUID())).isEmpty();
  }

  @Test
  void saveReplacesTheExistingCredential() {
    var refreshed = new RepositoryCredential("github", "access-2", null, null);
    store.save(integrationId, credential);
    store.save(integrationId, refreshed);

    assertThat(store.find(integrationId)).contains(refreshed);
  }

  @Test
  void deleteRemovesTheCredentialAndToleratesRepeats() {
    store.save(integrationId, credential);
    store.delete(integrationId);
    store.delete(integrationId);

    assertThat(store.find(integrationId)).isEmpty();
  }
}
