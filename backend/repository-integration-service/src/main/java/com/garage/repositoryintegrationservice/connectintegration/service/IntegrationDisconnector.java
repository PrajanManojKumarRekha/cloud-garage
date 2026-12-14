package com.garage.repositoryintegrationservice.connectintegration.service;

import java.util.UUID;

public interface IntegrationDisconnector {

  void disconnect(UUID projectId, UUID ownerUserId, String providerName);
}
