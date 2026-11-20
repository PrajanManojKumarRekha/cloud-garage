package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import com.garage.repositoryintegrationservice.connectintegration.repository.ProjectIntegrationStore;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ListIntegrationsService implements IntegrationLister {

  private final ProjectAccessGuard projectAccess;
  private final ProjectIntegrationStore integrations;

  public ListIntegrationsService(
      ProjectAccessGuard projectAccess, ProjectIntegrationStore integrations) {
    this.projectAccess = projectAccess;
    this.integrations = integrations;
  }

  @Override
  @Transactional(readOnly = true)
  public List<IntegrationResponse> list(UUID projectId, UUID ownerUserId) {
    projectAccess.requireOwned(projectId, ownerUserId);
    return integrations.findByProjectId(projectId).stream().map(IntegrationResponse::from).toList();
  }
}
