package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.connectintegration.repository.ProjectIntegrationStore;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialStore;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DisconnectIntegrationService implements IntegrationDisconnector {

  private final ProjectAccessGuard projectAccess;
  private final RepositoryProviders providers;
  private final ProjectIntegrationStore integrations;
  private final CredentialStore credentials;

  public DisconnectIntegrationService(
      ProjectAccessGuard projectAccess,
      RepositoryProviders providers,
      ProjectIntegrationStore integrations,
      CredentialStore credentials) {
    this.projectAccess = projectAccess;
    this.providers = providers;
    this.integrations = integrations;
    this.credentials = credentials;
  }

  @Override
  @Transactional
  public void disconnect(UUID projectId, UUID ownerUserId, String providerName) {
    projectAccess.requireOwned(projectId, ownerUserId);
    RepositoryProvider provider = providers.get(providerName);
    SourceControlProvider providerType = SourceControlProvider.fromValue(provider.name());

    ProjectIntegration integration =
        integrations
            .findByProjectIdAndProvider(projectId, providerType)
            .orElseThrow(IntegrationNotFoundException::new);

    // Remove the usable secret before marking the database row inactive.
    credentials.delete(integration.getIntegrationId());
    integration.deactivate();
    integrations.save(integration);
  }
}
