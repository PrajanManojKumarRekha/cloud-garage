package com.garage.repositoryintegrationservice.shared.exceptions;

/** The branch, tag or commit does not exist in the repository. Never echoes what was asked for. */
public final class RefNotFoundException extends RuntimeException {

  public RefNotFoundException() {
    super("The branch, tag or commit was not found");
  }
}
