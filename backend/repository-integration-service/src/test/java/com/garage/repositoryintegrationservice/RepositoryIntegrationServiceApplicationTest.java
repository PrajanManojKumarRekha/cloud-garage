package com.garage.repositoryintegrationservice;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialStore;
import com.garage.repositoryintegrationservice.integrations.credentials.InMemoryCredentialStore;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.test.web.servlet.MockMvc;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.utility.DockerImageName;

@SpringBootTest
@AutoConfigureMockMvc
@Testcontainers
class RepositoryIntegrationServiceApplicationTest {

  @Container @ServiceConnection
  static final PostgreSQLContainer<?> POSTGRES =
      new PostgreSQLContainer<>(DockerImageName.parse("postgres:17-alpine"));

  @Autowired private MockMvc mvc;

  @Autowired private CredentialStore credentialStore;

  @Autowired private OAuthProviderProperties oauthProperties;

  @Autowired private RepositoryProviders providers;

  @Test
  void contextLoads() {}

  @Test
  void testsUseTheInMemoryCredentialStoreFromTheSharedTestConfig() {
    assertThat(credentialStore).isInstanceOf(InMemoryCredentialStore.class);
  }

  @Test
  void bindsOAuthSettingsForBothProviders() {
    assertThat(oauthProperties.integrations()).containsOnlyKeys("github", "bitbucket");
    assertThat(oauthProperties.integrations().get("github").scopes()).isEqualTo("repo");
    assertThat(oauthProperties.integrations().get("bitbucket").scopes()).isEqualTo("repository");
  }

  @Test
  void registersGitHubAndBitbucketProviders() {
    assertThat(providers.get("github").name()).isEqualTo("github");
    assertThat(providers.get("bitbucket").name()).isEqualTo("bitbucket");
  }

  @Test
  void livenessProbeReportsUp() throws Exception {
    mvc.perform(get("/actuator/health/liveness"))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.status").value("UP"));
  }

  @Test
  void readinessProbeReportsUp() throws Exception {
    mvc.perform(get("/actuator/health/readiness"))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.status").value("UP"));
  }
}
