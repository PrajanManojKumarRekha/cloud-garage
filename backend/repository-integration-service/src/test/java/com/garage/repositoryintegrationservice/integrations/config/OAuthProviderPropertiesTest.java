package com.garage.repositoryintegrationservice.integrations.config;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties.ProviderSettings;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import org.junit.jupiter.api.Test;

class OAuthProviderPropertiesTest {

  @Test
  void neverPrintsTheClientSecret() {
    var settings =
        new ProviderSettings(
            "client-id", "super-secret", "http://localhost:4200/integrations/callback", "repo");

    assertThat(settings.toString()).contains("client-id").doesNotContain("super-secret");
  }

  @Test
  void remoteRepositoryDefaultsMissingBranchToMain() {
    assertThat(new RemoteRepository("garage", "https://github.com/a/garage", null).defaultBranch())
        .isEqualTo("main");
    assertThat(new RemoteRepository("garage", "https://github.com/a/garage", " ").defaultBranch())
        .isEqualTo("main");
  }
}
