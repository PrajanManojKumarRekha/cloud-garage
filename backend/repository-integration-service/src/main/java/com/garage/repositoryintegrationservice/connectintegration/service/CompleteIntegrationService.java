package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import com.garage.repositoryintegrationservice.connectintegration.dto.CallbackRequest;
import com.garage.repositoryintegrationservice.connectintegration.repository.OAuthStateStore;
import com.garage.repositoryintegrationservice.connectintegration.repository.ProjectIntegrationStore;
import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialStore;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import java.time.Instant;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CompleteIntegrationService implements IntegrationCompleter {

  private final ProjectAccessGuard projectAccess;
  private final RepositoryProviders providers;
  private final OAuthStateStore states;
  private final ProjectIntegrationStore integrations;
  private final CredentialStore credentials;

  public CompleteIntegrationService(
      ProjectAccessGuard projectAccess,
      RepositoryProviders providers,
      OAuthStateStore states,
      ProjectIntegrationStore integrations,
      CredentialStore credentials) {
    this.projectAccess = projectAccess;
    this.providers = providers;
    this.states = states;
    this.integrations = integrations;
    this.credentials = credentials;
  }

  @Override
  @Transactional
  public IntegrationResponse complete(
      UUID projectId, UUID ownerUserId, String providerName, CallbackRequest request) {
    projectAccess.requireOwned(projectId, ownerUserId);
    RepositoryProvider provider = providers.get(providerName);
    SourceControlProvider providerType = SourceControlProvider.fromValue(provider.name());

    OAuthState saved = states.findById(request.state()).orElseThrow(this::invalidState);
    if (!saved.matches(projectId, ownerUserId, providerType) || saved.isExpired(Instant.now())) {
      throw invalidState();
    }
    states.delete(saved);

    RepositoryCredential credential = provider.exchangeCode(request.code());
    ProjectIntegration integration =
        integrations
            .findByProjectIdAndProvider(projectId, providerType)
            .orElseGet(() -> new ProjectIntegration(projectId, providerType));
    integration.activate();
    ProjectIntegration persisted = integrations.save(integration);
    credentials.save(persisted.getIntegrationId(), credential);
    return IntegrationResponse.from(persisted);
  }

  private InvalidRequestException invalidState() {
    return new InvalidRequestException("Invalid or expired state");
  }
}
