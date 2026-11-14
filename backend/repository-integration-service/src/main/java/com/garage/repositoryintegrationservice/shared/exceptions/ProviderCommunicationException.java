package com.garage.repositoryintegrationservice.shared.exceptions;

/** GitHub or Bitbucket failed or could not be reached. Never carries token values. */
public final class ProviderCommunicationException extends RuntimeException {

  public ProviderCommunicationException(String message, Throwable cause) {
    super(message, cause);
  }
}
