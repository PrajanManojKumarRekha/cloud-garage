package com.garage.projectservice.shared.exceptions;

import java.util.UUID;

public final class ProjectNotFoundException extends RuntimeException {

  public ProjectNotFoundException(UUID projectId) {
    super("Project " + projectId + " was not found");
  }
}
