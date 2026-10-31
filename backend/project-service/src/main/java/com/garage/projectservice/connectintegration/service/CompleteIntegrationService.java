package com.garage.projectservice.connectintegration.service;

import static com.garage.projectservice.connectintegration.service.IntegrationValues.ACTIVE;
import static com.garage.projectservice.connectintegration.service.IntegrationValues.SOURCE_CONTROL;

import com.garage.projectservice.api.dto.IntegrationResponse;
import com.garage.projectservice.connectintegration.dto.CallbackRequest;
import com.garage.projectservice.connectintegration.repository.OAuthStateRepository;
import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import com.garage.projectservice.domain.model.OAuthState;
import com.garage.projectservice.domain.model.ProjectIntegration;
import com.garage.projectservice.integrations.credentials.CredentialStore;
import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import java.time.Instant;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CompleteIntegrationService {

  private final ProjectAccessGuard projectAccess;
  private final RepositoryProviders providers;
  private final OAuthStateRepository states;
  private final ProjectIntegrationRepository integrations;
  private final CredentialStore credentials;

  public CompleteIntegrationService(
      ProjectAccessGuard projectAccess,
      RepositoryProviders providers,
      OAuthStateRepository states,
      ProjectIntegrationRepository integrations,
      CredentialStore credentials) {
    this.projectAccess = projectAccess;
    this.providers = providers;
    this.states = states;
    this.integrations = integrations;
    this.credentials = credentials;
  }

  @Transactional
  public IntegrationResponse complete(
      UUID projectId, UUID ownerUserId, String providerName, CallbackRequest request) {
    projectAccess.requireOwned(projectId, ownerUserId);
    RepositoryProvider provider = providers.get(providerName);

    OAuthState saved = states.findById(request.state()).orElseThrow(this::invalidState);
    if (!saved.matches(projectId, ownerUserId, provider.name()) || saved.isExpired(Instant.now())) {
      throw invalidState();
    }
    states.delete(saved); // single use: the same state can never be replayed

    RepositoryCredential credential = provider.exchangeCode(request.code());

    ProjectIntegration integration =
        integrations
            .findByProjectIdAndIntegrationTypeAndProvider(
                projectId, SOURCE_CONTROL, provider.name())
            .orElseGet(
                () ->
                    new ProjectIntegration(
                        projectId, SOURCE_CONTROL, provider.name(), null, ACTIVE));
    integration.updateStatus(ACTIVE);
    ProjectIntegration persisted = integrations.save(integration);
    credentials.save(persisted.getIntegrationId(), credential);
    return IntegrationResponse.from(persisted);
  }

  private InvalidRequestException invalidState() {
    return new InvalidRequestException("Invalid or expired state");
  }
}
