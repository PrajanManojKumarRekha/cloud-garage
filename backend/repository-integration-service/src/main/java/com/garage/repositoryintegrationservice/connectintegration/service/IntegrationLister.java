package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import java.util.List;
import java.util.UUID;

public interface IntegrationLister {

  List<IntegrationResponse> list(UUID projectId, UUID ownerUserId);
}
