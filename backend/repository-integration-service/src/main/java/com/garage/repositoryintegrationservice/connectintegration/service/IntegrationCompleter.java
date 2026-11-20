package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import com.garage.repositoryintegrationservice.connectintegration.dto.CallbackRequest;
import java.util.UUID;

public interface IntegrationCompleter {

  IntegrationResponse complete(
      UUID projectId, UUID ownerUserId, String providerName, CallbackRequest request);
}
