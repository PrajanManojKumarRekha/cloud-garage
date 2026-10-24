package com.garage.projectservice.integrations.credentials;

import com.azure.core.exception.HttpResponseException;
import com.azure.core.exception.ResourceNotFoundException;
import com.azure.security.keyvault.secrets.SecretClient;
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
      secrets.setSecret(name, value);
    } catch (HttpResponseException e) {
      if (e.getResponse() == null || e.getResponse().getStatusCode() != CONFLICT) {
        throw new CredentialStoreException("save", integrationId, e);
      }
      // A soft-deleted secret still holds this name; restore it, then overwrite it.
      try {
        secrets.beginRecoverDeletedSecret(name).waitForCompletion();
        secrets.setSecret(name, value);
      } catch (RuntimeException retry) {
        throw new CredentialStoreException("save", integrationId, retry);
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

  static String secretName(UUID integrationId) {
    return "repo-cred-" + integrationId;
  }
}
