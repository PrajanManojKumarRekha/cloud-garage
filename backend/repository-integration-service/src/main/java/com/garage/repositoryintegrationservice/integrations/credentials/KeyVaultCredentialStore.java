package com.garage.repositoryintegrationservice.integrations.credentials;

import com.azure.core.exception.HttpResponseException;
import com.azure.core.exception.ResourceNotFoundException;
import com.azure.security.keyvault.secrets.SecretClient;
import java.time.Duration;
import java.util.Optional;
import java.util.UUID;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import tools.jackson.databind.json.JsonMapper;

/** Stores each credential as one JSON secret in Azure Key Vault. */
@Component
@ConditionalOnProperty(name = "garage.credentials.store", havingValue = "key-vault")
public class KeyVaultCredentialStore implements CredentialStore {

  private static final int CONFLICT = 409;
  private static final int MAX_SAVE_ATTEMPTS = 6;

  private final SecretClient secrets;
  private final JsonMapper jsonMapper;

  public KeyVaultCredentialStore(SecretClient secrets, JsonMapper jsonMapper) {
    this.secrets = secrets;
    this.jsonMapper = jsonMapper;
  }

  @Override
  public void save(UUID integrationId, RepositoryCredential credential) {
    String name = secretName(integrationId);
    String value = jsonMapper.writeValueAsString(credential);
    try {
      for (int attempt = 1; ; attempt++) {
        try {
          secrets.setSecret(name, value);
          return;
        } catch (HttpResponseException e) {
          if (!isConflict(e) || attempt == MAX_SAVE_ATTEMPTS) {
            throw e;
          }
          // A deleted secret still holds this name. Restore it if it is soft-deleted;
          // otherwise a purge is finishing and the name frees up within seconds.
          if (!recoverIfSoftDeleted(name)) {
            pause(attempt);
          }
        }
      }
    } catch (RuntimeException e) {
      throw new CredentialStoreException("save", integrationId, e);
    }
  }

  @Override
  public Optional<RepositoryCredential> find(UUID integrationId) {
    try {
      String value = secrets.getSecret(secretName(integrationId)).getValue();
      return Optional.of(jsonMapper.readValue(value, RepositoryCredential.class));
    } catch (ResourceNotFoundException e) {
      return Optional.empty();
    } catch (RuntimeException e) {
      throw new CredentialStoreException("read", integrationId, e);
    }
  }

  @Override
  public void delete(UUID integrationId) {
    String name = secretName(integrationId);
    try {
      secrets.beginDeleteSecret(name).waitForCompletion();
      // Purge so a revoked token does not linger for the vault's soft-delete period.
      secrets.purgeDeletedSecret(name);
    } catch (ResourceNotFoundException e) {
      // Already gone.
    } catch (RuntimeException e) {
      throw new CredentialStoreException("delete", integrationId, e);
    }
  }

  private boolean recoverIfSoftDeleted(String name) {
    try {
      secrets.beginRecoverDeletedSecret(name).waitForCompletion();
      return true;
    } catch (ResourceNotFoundException e) {
      return false;
    } catch (HttpResponseException e) {
      if (isConflict(e)) {
        return false;
      }
      throw e;
    }
  }

  private static boolean isConflict(HttpResponseException e) {
    return e.getResponse() != null && e.getResponse().getStatusCode() == CONFLICT;
  }

  private static void pause(int attempt) {
    try {
      Thread.sleep(Duration.ofSeconds(attempt));
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw new IllegalStateException("Interrupted while waiting for Key Vault", e);
    }
  }

  static String secretName(UUID integrationId) {
    return "repo-cred-" + integrationId;
  }
}
