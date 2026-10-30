package com.garage.projectservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.LinkedRepositoryResponse;
import com.garage.projectservice.connectintegration.dto.LinkRepositoryRequest;
import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import com.garage.projectservice.connectintegration.repository.RepositoryLinkRepository;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.ProjectIntegration;
import com.garage.projectservice.integrations.credentials.CredentialRefresher;
import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import com.garage.projectservice.integrations.models.RemoteRepository;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import com.garage.projectservice.shared.exceptions.IntegrationNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class LinkRepositoryServiceTest {

  private final UUID projectId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();
  private final UUID integrationId = UUID.randomUUID();
  private final LinkRepositoryRequest request = new LinkRepositoryRequest("octocat/hello-world");
  private final RepositoryCredential credential =
      new RepositoryCredential("github", "token", null, null);
  private final RemoteRepository remote =
      new RemoteRepository("hello-world", "https://github.com/octocat/hello-world", "main");

  @Mock private ProjectAccessGuard projectAccess;
  @Mock private RepositoryProviders providers;
  @Mock private RepositoryProvider provider;
  @Mock private ProjectIntegrationRepository integrations;
  @Mock private CredentialRefresher credentialRefresher;
  @Mock private RepositoryLinkRepository repositories;
  @InjectMocks private LinkRepositoryService service;

  @BeforeEach
  void setUp() {
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
  }

  @Test
  void linksTheRepositoryUsingAFreshToken() {
    givenIntegration("active");
    when(credentialRefresher.freshCredential(integrationId, provider)).thenReturn(credential);
    when(provider.fetchRepository(credential, "octocat", "hello-world")).thenReturn(remote);
    when(repositories.findFirstByProjectIdAndProvider(projectId, "github"))
        .thenReturn(Optional.empty());
    when(repositories.save(any())).thenAnswer(invocation -> invocation.getArgument(0));

    LinkedRepositoryResponse response = service.link(projectId, ownerId, "github", request);

    assertThat(response.name()).isEqualTo("hello-world");
    assertThat(response.url()).isEqualTo("https://github.com/octocat/hello-world");
    assertThat(response.provider()).isEqualTo("github");
    assertThat(response.defaultBranch()).isEqualTo("main");
  }

  @Test
  void replacesThePreviouslyLinkedRepository() {
    CodeRepository existing =
        new CodeRepository(projectId, "old", "https://github.com/octocat/old", "github", "master");
    givenIntegration("active");
    when(credentialRefresher.freshCredential(integrationId, provider)).thenReturn(credential);
    when(provider.fetchRepository(credential, "octocat", "hello-world")).thenReturn(remote);
    when(repositories.findFirstByProjectIdAndProvider(projectId, "github"))
        .thenReturn(Optional.of(existing));
    when(repositories.save(existing)).thenReturn(existing);

    LinkedRepositoryResponse response = service.link(projectId, ownerId, "github", request);

    assertThat(response.name()).isEqualTo("hello-world");
    assertThat(response.defaultBranch()).isEqualTo("main");
    verify(repositories).save(existing);
  }

  @Test
  void requiresAConnectedIntegration() {
    when(integrations.findByProjectIdAndIntegrationTypeAndProvider(
            projectId, "source_control", "github"))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.link(projectId, ownerId, "github", request))
        .isInstanceOf(IntegrationNotFoundException.class);
    verifyNoInteractions(credentialRefresher, repositories);
  }

  @Test
  void treatsADisconnectedIntegrationAsMissing() {
    givenIntegration("inactive");

    assertThatThrownBy(() -> service.link(projectId, ownerId, "github", request))
        .isInstanceOf(IntegrationNotFoundException.class);
    verifyNoInteractions(credentialRefresher, repositories);
  }

  private void givenIntegration(String status) {
    ProjectIntegration integration =
        new ProjectIntegration(projectId, "source_control", "github", null, status);
    ReflectionTestUtils.setField(integration, "integrationId", integrationId);
    when(integrations.findByProjectIdAndIntegrationTypeAndProvider(
            projectId, "source_control", "github"))
        .thenReturn(Optional.of(integration));
  }
}
