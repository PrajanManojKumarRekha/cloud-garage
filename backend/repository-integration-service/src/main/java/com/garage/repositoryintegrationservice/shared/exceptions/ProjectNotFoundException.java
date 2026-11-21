package com.garage.repositoryintegrationservice.shared.exceptions;

/**
 * The project does not exist, was deleted, or belongs to another user. The three are deliberately
 * not told apart, so a caller cannot learn whether someone else's project exists.
 */
public final class ProjectNotFoundException extends RuntimeException {

  public ProjectNotFoundException() {
    super("Project not found");
  }
}
