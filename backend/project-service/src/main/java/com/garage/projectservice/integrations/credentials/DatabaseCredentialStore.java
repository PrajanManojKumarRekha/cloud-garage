package com.garage.projectservice.integrations.credentials;

import java.util.Optional;
import java.util.UUID;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/**
 * Persistent credential storage using PostgreSQL and AES-256-GCM encryption.
 *
 * <p>Implements CredentialStore interface: encrypts tokens before database storage, decrypts when
 * retrieving. Each token is encrypted with a random nonce, preventing pattern attacks. Survives
 * container restarts (data in PostgreSQL).
 *
 * <p>Activated when: garage.credentials.store=database Required: GARAGE_CREDENTIALS_ENCRYPTION_KEY
 * environment variable (64 hex chars)
 */
@Component
@ConditionalOnProperty(name = "garage.credentials.store", havingValue = "database")
public class DatabaseCredentialStore implements CredentialStore {

  private final StoredCredentialRepository repository;
  private final String encryptionKey;

  public DatabaseCredentialStore(
      StoredCredentialRepository repository,
      CredentialEncryptionConfiguration.EncryptionKeyProperties keyProperties) {
    this.repository = repository;
    this.encryptionKey = keyProperties.getKey();
  }

  /**
   * Save credential: encrypt tokens and store in database.
   *
   * @param integrationId UUID of the project's GitHub/Bitbucket connection
   * @param credential OAuth token(s) to store
   */
  @Override
  public void save(UUID integrationId, RepositoryCredential credential) {
    // Encrypt tokens using AES-256-GCM
    String encryptedAccessToken =
        CredentialEncryption.encrypt(credential.accessToken(), encryptionKey);
    String encryptedRefreshToken =
        credential.refreshToken() != null
            ? CredentialEncryption.encrypt(credential.refreshToken(), encryptionKey)
            : null;

    // Create or update database row
    StoredCredential stored =
        new StoredCredential(
            integrationId, encryptedAccessToken, encryptedRefreshToken, credential.expiresAt());
    repository.save(stored);
  }

  /**
   * Retrieve credential: fetch from database and decrypt tokens.
   *
   * @param integrationId UUID of the project's GitHub/Bitbucket connection
   * @return Optional containing decrypted credential, empty if not found
   */
  @Override
  public Optional<RepositoryCredential> find(UUID integrationId) {
    return repository
        .findByIntegrationId(integrationId)
        .map(
            stored -> {
              // Decrypt tokens
              String accessToken =
                  CredentialEncryption.decrypt(stored.getAccessTokenEncrypted(), encryptionKey);
              String refreshToken =
                  stored.getRefreshTokenEncrypted() != null
                      ? CredentialEncryption.decrypt(
                          stored.getRefreshTokenEncrypted(), encryptionKey)
                      : null;

              // Return as RepositoryCredential (plaintext in memory only)
              return new RepositoryCredential(
                  "github", accessToken, refreshToken, stored.getExpiresAt());
            });
  }

  /**
   * Delete credential: remove from database.
   *
   * @param integrationId UUID of the project's GitHub/Bitbucket connection
   */
  @Override
  public void delete(UUID integrationId) {
    repository.deleteById(integrationId);
  }
}
