package com.garage.projectservice.connectintegration.service;

import com.garage.projectservice.api.dto.IntegrationResponse;
import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ListIntegrationsService {

  private final ProjectAccessGuard projectAccess;
  private final ProjectIntegrationRepository integrations;

  public ListIntegrationsService(
      ProjectAccessGuard projectAccess, ProjectIntegrationRepository integrations) {
    this.projectAccess = projectAccess;
    this.integrations = integrations;
  }

  @Transactional(readOnly = true)
  public List<IntegrationResponse> list(UUID projectId, UUID ownerUserId) {
    projectAccess.requireOwned(projectId, ownerUserId);
    return integrations.findByProjectId(projectId).stream().map(IntegrationResponse::from).toList();
  }
}
