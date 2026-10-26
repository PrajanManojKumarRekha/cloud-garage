package com.garage.projectservice.shared.exceptions;

import java.util.UUID;

public final class RepositoryInUseException extends RuntimeException {

  public RepositoryInUseException(UUID repositoryId) {
    super("Repository " + repositoryId + " is referenced by project components");
  }
}
