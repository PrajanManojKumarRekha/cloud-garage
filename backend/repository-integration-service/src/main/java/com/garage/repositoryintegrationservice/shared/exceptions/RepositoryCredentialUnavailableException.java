package com.garage.repositoryintegrationservice.shared.exceptions;

/**
 * The repository has no usable credential: it was never connected, or the provider rejected or
 * would not renew the stored one. The user must reconnect.
 */
public final class RepositoryCredentialUnavailableException extends RuntimeException {

  public RepositoryCredentialUnavailableException() {
    super("The repository has no connected credential, so its files cannot be read");
  }

  public RepositoryCredentialUnavailableException(String message) {
    super(message);
  }
}
