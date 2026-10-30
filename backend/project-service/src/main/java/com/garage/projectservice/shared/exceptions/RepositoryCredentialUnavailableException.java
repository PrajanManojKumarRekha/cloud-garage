package com.garage.projectservice.shared.exceptions;

public final class RepositoryCredentialUnavailableException extends RuntimeException {

  public RepositoryCredentialUnavailableException() {
    super("The repository has no connected credential, so its files cannot be read");
  }

  public RepositoryCredentialUnavailableException(String message) {
    super(message);
  }
}
