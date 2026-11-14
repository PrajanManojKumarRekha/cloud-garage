package com.garage.repositoryintegrationservice.integrations.credentials;

import static org.assertj.core.api.Assertions.assertThat;

import com.azure.security.keyvault.secrets.SecretClient;
import org.junit.jupiter.api.Test;
import org.springframework.boot.autoconfigure.AutoConfigurations;
import org.springframework.boot.autoconfigure.context.PropertyPlaceholderAutoConfiguration;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;
import tools.jackson.databind.json.JsonMapper;

class CredentialStoreSelectionTest {

  private final ApplicationContextRunner runner =
      new ApplicationContextRunner()
          .withConfiguration(AutoConfigurations.of(PropertyPlaceholderAutoConfiguration.class))
          .withBean(JsonMapper.class, () -> JsonMapper.builder().build())
          .withUserConfiguration(
              InMemoryCredentialStore.class,
              KeyVaultCredentialStore.class,
              KeyVaultCredentialStoreConfig.class);

  @Test
  void inMemorySettingLoadsOnlyTheMemoryStore() {
    runner
        .withPropertyValues("garage.credentials.store=in-memory")
        .run(
            context -> {
              assertThat(context).hasSingleBean(CredentialStore.class);
              assertThat(context).hasSingleBean(InMemoryCredentialStore.class);
              assertThat(context).doesNotHaveBean(SecretClient.class);
            });
  }

  @Test
  void keyVaultSettingLoadsOnlyTheKeyVaultStore() {
    runner
        .withPropertyValues(
            "garage.credentials.store=key-vault",
            "garage.credentials.key-vault.uri=https://example.vault.azure.net/")
        .run(
            context -> {
              assertThat(context).hasSingleBean(CredentialStore.class);
              assertThat(context).hasSingleBean(KeyVaultCredentialStore.class);
            });
  }

  @Test
  void noSettingLoadsNoStore() {
    runner.run(context -> assertThat(context).doesNotHaveBean(CredentialStore.class));
  }

  @Test
  void keyVaultWithoutAVaultUriFailsToStart() {
    runner
        .withPropertyValues("garage.credentials.store=key-vault")
        .run(
            context ->
                assertThat(context.getStartupFailure())
                    .hasStackTraceContaining("garage.credentials.key-vault.uri"));
  }
}
