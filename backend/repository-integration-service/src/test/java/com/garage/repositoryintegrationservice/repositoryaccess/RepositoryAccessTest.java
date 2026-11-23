package com.garage.repositoryintegrationservice.repositoryaccess;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialRefresher;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.projects.ProjectAccessClient;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.persistence.repository.CodeRepositoryCrudRepository;
import com.garage.repositoryintegrationservice.persistence.repository.ProjectIntegrationCrudRepository;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class RepositoryAccessTest {

  private final UUID projectId = UUID.randomUUID();
  private final UUID repositoryId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();
  private final UUID integrationId = UUID.randomUUID();
  private final RepositoryCredential credential =
      new RepositoryCredential("github", "secret-token", null, null);
  private final CodeRepository repository =
      new CodeRepository(
          projectId, SourceControlProvider.GITHUB, "app", "https://github.com/team/app", "main");

  @Mock private ProjectAccessClient projectAccess;
  @Mock private CodeRepositoryCrudRepository repositories;
  @Mock private ProjectIntegrationCrudRepository integrations;
  @Mock private RepositoryProviders providers;
  @Mock private RepositoryProvider provider;
  @Mock private CredentialRefresher credentialRefresher;

  private RepositoryAccess access;

  @BeforeEach
  void setUp() {
    access =
        new RepositoryAccess(
            projectAccess, repositories, integrations, providers, credentialRefresher);
  }

  private void givenRepository() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github")).thenReturn(provider);
  }

  private void givenActiveIntegration() {
    ProjectIntegration integration =
        new ProjectIntegration(projectId, SourceControlProvider.GITHUB);
    ReflectionTestUtils.setField(integration, "integrationId", integrationId);
    when(integrations.findByProjectIdAndProvider(projectId, SourceControlProvider.GITHUB))
        .thenReturn(Optional.of(integration));
  }

  @Test
  void returnsTheRepositoryProviderAndAFreshCredential() {
    givenRepository();
    givenActiveIntegration();
    when(credentialRefresher.freshCredential(integrationId, provider)).thenReturn(credential);

    RepositoryAccess.Access result = access.open(projectId, repositoryId, ownerId);

    assertThat(result.repository()).isSameAs(repository);
    assertThat(result.provider()).isSameAs(provider);
    assertThat(result.credential()).isSameAs(credential);
  }

  @Test
  void aProjectTheUserDoesNotOwnIsRefusedBeforeAnythingElseIsLookedUp() {
    doThrow(new ProjectNotFoundException()).when(projectAccess).requireOwned(projectId, ownerId);

    assertThatThrownBy(() -> access.open(projectId, repositoryId, ownerId))
        .isInstanceOf(ProjectNotFoundException.class);

    verifyNoInteractions(repositories, integrations, providers, credentialRefresher);
  }

  @Test
  void aRepositoryThatIsNotInTheProjectIsNotFound() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> access.open(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryNotFoundException.class);

    verifyNoInteractions(integrations, credentialRefresher);
  }

  @Test
  void aProjectWithoutAnActiveIntegrationHasNoCredential() {
    givenRepository();
    when(integrations.findByProjectIdAndProvider(projectId, SourceControlProvider.GITHUB))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> access.open(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);

    verifyNoInteractions(credentialRefresher);
  }

  @Test
  void aConnectionTheProviderWillNotRenewAsksTheUserToReconnect() {
    givenRepository();
    givenActiveIntegration();
    when(credentialRefresher.freshCredential(integrationId, provider))
        .thenThrow(new InvalidRequestException("refresh refused"));

    assertThatThrownBy(() -> access.open(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class)
        .hasMessageContaining("reconnect")
        .hasMessageNotContaining("secret-token");
  }
}
