package com.garage.projectservice.api.dto;

import com.garage.projectservice.domain.model.ProjectIntegration;
import java.util.UUID;

public record IntegrationResponse(
    UUID id, String integrationType, String provider, String externalResourceId, String status) {

  public static IntegrationResponse from(ProjectIntegration integration) {
    return new IntegrationResponse(
        integration.getIntegrationId(),
        integration.getIntegrationType(),
        integration.getProvider(),
        integration.getExternalResourceId(),
        integration.getStatus());
  }
}
