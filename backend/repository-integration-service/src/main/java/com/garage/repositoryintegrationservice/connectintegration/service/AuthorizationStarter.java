package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.api.dto.AuthorizationUrlResponse;
import java.util.UUID;

public interface AuthorizationStarter {

  AuthorizationUrlResponse authorize(UUID projectId, UUID ownerUserId, String providerName);
}
