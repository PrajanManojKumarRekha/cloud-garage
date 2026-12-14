package com.garage.repositoryintegrationservice.integrations.credentials;

import com.azure.identity.DefaultAzureCredentialBuilder;
import com.azure.security.keyvault.secrets.SecretClient;
import com.azure.security.keyvault.secrets.SecretClientBuilder;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration(proxyBeanMethods = false)
@ConditionalOnProperty(name = "garage.credentials.store", havingValue = "key-vault")
class KeyVaultCredentialStoreConfig {

  // DefaultAzureCredential uses the app's managed identity in Azure and `az login` locally,
  // so no secret is needed to reach the vault.
  @Bean
  SecretClient credentialSecretClient(
      @Value("${garage.credentials.key-vault.uri}") String vaultUri) {
    return new SecretClientBuilder()
        .vaultUrl(vaultUri)
        .credential(new DefaultAzureCredentialBuilder().build())
        .buildClient();
  }
}
