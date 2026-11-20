package com.garage.repositoryintegrationservice.connectintegration.service;

import com.garage.repositoryintegrationservice.integrations.projects.ProjectAccessChecker;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Component;

/** Ensures Project Service recognizes the caller as the owner before integration data is used. */
@Component
public class ProjectAccessGuard {

  private final ProjectAccessChecker projects;

  public ProjectAccessGuard(ProjectAccessChecker projects) {
    this.projects = projects;
  }

  public void requireOwned(UUID projectId, UUID userId) {
    if (!projects.canAccess(projectId, userId)) {
      throw new ProjectNotFoundException(projectId);
    }
  }
}
