package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.api.dto.LinkedRepositoryResponse;
import com.garage.repositoryintegrationservice.connectintegration.dto.LinkRepositoryRequest;
import java.util.UUID;

public interface RepositoryLinker {

  LinkedRepositoryResponse link(
      UUID projectId, UUID ownerUserId, String providerName, LinkRepositoryRequest request);
}
