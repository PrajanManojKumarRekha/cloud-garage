package com.garage.projectservice.connectintegration.service;

import com.garage.projectservice.connectintegration.repository.IntegrationProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Component;

/** Ensures the caller owns the (non-deleted) project before an integration is touched. */
@Component
public class ProjectAccessGuard {

  private final IntegrationProjectRepository projects;

  public ProjectAccessGuard(IntegrationProjectRepository projects) {
    this.projects = projects;
  }

  public void requireOwned(UUID projectId, UUID ownerUserId) {
    if (!projects.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)) {
      throw new ProjectNotFoundException(projectId);
    }
  }
}
