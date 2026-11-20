package com.garage.repositoryintegrationservice.api.dto;

import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import java.util.UUID;

public record IntegrationResponse(
    UUID id, String integrationType, String provider, String externalResourceId, String status) {

  public static IntegrationResponse from(ProjectIntegration integration) {
    return new IntegrationResponse(
        integration.getIntegrationId(),
        "source_control",
        integration.getProvider().toValue(),
        null,
        integration.getStatus().name().toLowerCase(java.util.Locale.ROOT));
  }
}
