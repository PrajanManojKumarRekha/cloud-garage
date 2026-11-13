package com.garage.projectservice.integrations.credentials;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Configuration;

/**
 * Spring configuration for credential encryption.
 *
 * <p>Loads encryption key from environment variable and validates it at startup. Fails fast with a
 * clear error if the key is missing or invalid.
 *
 * <p>Key must be 64 hex characters (32 bytes for AES-256). Generate locally with: {@code openssl
 * rand -hex 32}
 */
@Configuration
@ConditionalOnProperty(name = "garage.credentials.store", havingValue = "database")
@EnableConfigurationProperties(CredentialEncryptionConfiguration.EncryptionKeyProperties.class)
public class CredentialEncryptionConfiguration {

  public CredentialEncryptionConfiguration(EncryptionKeyProperties keyProperties) {
    // Validate at startup: fail fast if key is missing or invalid
    CredentialEncryption.validateKey(keyProperties.getKey());
  }

  /** Properties for encryption key from environment. */
  @ConfigurationProperties(prefix = "garage.credentials.encryption")
  public static class EncryptionKeyProperties {

    private String key;

    public String getKey() {
      return key;
    }

    public void setKey(String key) {
      this.key = key;
    }
  }
}
