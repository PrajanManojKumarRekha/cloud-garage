package com.garage.repositoryintegrationservice.integrations.credentials;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import tools.jackson.databind.json.JsonMapper;

/**
 * Talks to a real Key Vault, signed in through DefaultAzureCredential (az login locally). Skipped
 * unless REPO_CREDENTIALS_VAULT_URI is set, and never picked up by `./mvnw verify`.
 */
@EnabledIfEnvironmentVariable(named = "REPO_CREDENTIALS_VAULT_URI", matches = "https://.+")
class KeyVaultCredentialStoreLiveIT {

  private final CredentialStore store =
      new KeyVaultCredentialStore(
          new KeyVaultCredentialStoreConfig()
              .credentialSecretClient(System.getenv("REPO_CREDENTIALS_VAULT_URI")),
          JsonMapper.builder().build());

  @Test
  void savesReadsReplacesDeletesAndReconnectsARealSecret() {
    UUID integrationId = UUID.randomUUID();
    var first = new RepositoryCredential("github", "live-test-access-1", null, null);
    var refreshed =
        new RepositoryCredential(
            "github",
            "live-test-access-2",
            "live-test-refresh",
            Instant.parse("2026-12-01T00:00:00Z"));
    try {
      store.save(integrationId, first);
      assertThat(store.find(integrationId)).contains(first);

      store.save(integrationId, refreshed);
      assertThat(store.find(integrationId)).contains(refreshed);

      store.delete(integrationId);
      assertThat(store.find(integrationId)).isEmpty();

      // A project that disconnects and reconnects right away reuses the same secret name.
      store.save(integrationId, first);
      assertThat(store.find(integrationId)).contains(first);
    } finally {
      store.delete(integrationId);
    }
  }
}
