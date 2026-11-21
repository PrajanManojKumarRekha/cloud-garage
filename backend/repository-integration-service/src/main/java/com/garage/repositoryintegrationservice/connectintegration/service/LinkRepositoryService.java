package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.api.dto.LinkedRepositoryResponse;
import com.garage.repositoryintegrationservice.connectintegration.dto.LinkRepositoryRequest;
import com.garage.repositoryintegrationservice.connectintegration.repository.ProjectIntegrationStore;
import com.garage.repositoryintegrationservice.connectintegration.repository.RepositoryLinkStore;
import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.integrations.projects.ProjectMetadataStore;
import com.garage.repositoryintegrationservice.integrations.projects.RepositoryMetadata;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class LinkRepositoryService implements RepositoryLinker {

  private final ProjectAccessGuard projectAccess;
  private final RepositoryProviders providers;
  private final ProjectIntegrationStore integrations;
  private final CredentialProvider credentials;
  private final RepositoryLinkStore repositories;
  private final ProjectMetadataStore projectMetadata;

  public LinkRepositoryService(
      ProjectAccessGuard projectAccess,
      RepositoryProviders providers,
      ProjectIntegrationStore integrations,
      CredentialProvider credentials,
      RepositoryLinkStore repositories,
      ProjectMetadataStore projectMetadata) {
    this.projectAccess = projectAccess;
    this.providers = providers;
    this.integrations = integrations;
    this.credentials = credentials;
    this.repositories = repositories;
    this.projectMetadata = projectMetadata;
  }

  @Override
  @Transactional
  public LinkedRepositoryResponse link(
      UUID projectId, UUID ownerUserId, String providerName, LinkRepositoryRequest request) {
    projectAccess.requireOwned(projectId, ownerUserId);
    RepositoryProvider provider = providers.get(providerName);
    SourceControlProvider providerType = SourceControlProvider.fromValue(provider.name());

    ProjectIntegration integration =
        integrations
            .findByProjectIdAndProvider(projectId, providerType)
            .filter(ProjectIntegration::isActive)
            .orElseThrow(IntegrationNotFoundException::new);
    RepositoryCredential credential =
        credentials.freshCredential(integration.getIntegrationId(), provider);
    RemoteRepository remote = provider.fetchRepository(credential, request.owner(), request.repo());

    CodeRepository repository =
        repositories
            .findFirstByProjectIdAndProvider(projectId, providerType)
            .orElseGet(
                () ->
                    new CodeRepository(
                        projectId,
                        providerType,
                        remote.name(),
                        remote.url(),
                        remote.defaultBranch()));
    repository.update(remote.name(), remote.url(), remote.defaultBranch());
    CodeRepository saved = repositories.save(repository);

    projectMetadata.saveRepository(
        projectId,
        new RepositoryMetadata(
            saved.getRepositoryId(),
            saved.getName(),
            saved.getRepositoryUrl(),
            saved.getProvider().toValue(),
            saved.getDefaultBranch()));
    return LinkedRepositoryResponse.from(saved);
  }
}
