package com.garage.projectservice.shared.exceptions;

import java.util.UUID;

public final class RepositoryNotFoundException extends RuntimeException {

  public RepositoryNotFoundException(UUID repositoryId) {
    super("Repository " + repositoryId + " was not found");
  }
}
