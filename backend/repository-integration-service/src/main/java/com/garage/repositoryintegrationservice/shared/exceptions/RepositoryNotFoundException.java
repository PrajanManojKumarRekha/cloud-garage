package com.garage.repositoryintegrationservice.shared.exceptions;

import java.util.UUID;

/** No repository with this id is linked to the project. */
public final class RepositoryNotFoundException extends RuntimeException {

  public RepositoryNotFoundException(UUID repositoryId) {
    super("Repository " + repositoryId + " was not found");
  }
}
