package com.garage.projectservice.connectintegration.service;

import static com.garage.projectservice.connectintegration.service.IntegrationValues.ACTIVE;
import static com.garage.projectservice.connectintegration.service.IntegrationValues.SOURCE_CONTROL;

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
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class LinkRepositoryService {

  private final ProjectAccessGuard projectAccess;
  private final RepositoryProviders providers;
  private final ProjectIntegrationRepository integrations;
  private final CredentialRefresher credentialRefresher;
  private final RepositoryLinkRepository repositories;

  public LinkRepositoryService(
      ProjectAccessGuard projectAccess,
      RepositoryProviders providers,
      ProjectIntegrationRepository integrations,
      CredentialRefresher credentialRefresher,
      RepositoryLinkRepository repositories) {
    this.projectAccess = projectAccess;
    this.providers = providers;
    this.integrations = integrations;
    this.credentialRefresher = credentialRefresher;
    this.repositories = repositories;
  }

  @Transactional
  public LinkedRepositoryResponse link(
      UUID projectId, UUID ownerUserId, String providerName, LinkRepositoryRequest request) {
    projectAccess.requireOwned(projectId, ownerUserId);
    RepositoryProvider provider = providers.get(providerName);

    ProjectIntegration integration =
        integrations
            .findByProjectIdAndIntegrationTypeAndProvider(
                projectId, SOURCE_CONTROL, provider.name())
            .filter(found -> ACTIVE.equals(found.getStatus()))
            .orElseThrow(IntegrationNotFoundException::new);

    RepositoryCredential credential =
        credentialRefresher.freshCredential(integration.getIntegrationId(), provider);
    RemoteRepository remote = provider.fetchRepository(credential, request.owner(), request.repo());

    // One linked repository per provider per project: linking again replaces the previous one.
    CodeRepository repository =
        repositories
            .findFirstByProjectIdAndProvider(projectId, provider.name())
            .orElseGet(
                () ->
                    new CodeRepository(
                        projectId,
                        remote.name(),
                        remote.url(),
                        provider.name(),
                        remote.defaultBranch()));
    repository.update(remote.name(), remote.url(), remote.defaultBranch());
    return LinkedRepositoryResponse.from(repositories.save(repository));
  }
}
