package com.garage.projectservice.connectintegration.service;

import static com.garage.projectservice.connectintegration.service.IntegrationValues.INACTIVE;
import static com.garage.projectservice.connectintegration.service.IntegrationValues.SOURCE_CONTROL;

import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import com.garage.projectservice.domain.model.ProjectIntegration;
import com.garage.projectservice.integrations.credentials.CredentialStore;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import com.garage.projectservice.shared.exceptions.IntegrationNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DisconnectIntegrationService {

  private final ProjectAccessGuard projectAccess;
  private final RepositoryProviders providers;
  private final ProjectIntegrationRepository integrations;
  private final CredentialStore credentials;

  public DisconnectIntegrationService(
      ProjectAccessGuard projectAccess,
      RepositoryProviders providers,
      ProjectIntegrationRepository integrations,
      CredentialStore credentials) {
    this.projectAccess = projectAccess;
    this.providers = providers;
    this.integrations = integrations;
    this.credentials = credentials;
  }

  @Transactional
  public void disconnect(UUID projectId, UUID ownerUserId, String providerName) {
    projectAccess.requireOwned(projectId, ownerUserId);
    RepositoryProvider provider = providers.get(providerName);

    ProjectIntegration integration =
        integrations
            .findByProjectIdAndIntegrationTypeAndProvider(
                projectId, SOURCE_CONTROL, provider.name())
            .orElseThrow(IntegrationNotFoundException::new);

    // Delete the secret first: if the status update then fails, nothing usable is left behind.
    credentials.delete(integration.getIntegrationId());
    integration.updateStatus(INACTIVE);
    integrations.save(integration);
  }
}
