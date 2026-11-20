package com.garage.repositoryintegrationservice.integrations.projects;

import java.util.UUID;

public interface ProjectAccessChecker {

  boolean canAccess(UUID projectId, UUID userId);
}
