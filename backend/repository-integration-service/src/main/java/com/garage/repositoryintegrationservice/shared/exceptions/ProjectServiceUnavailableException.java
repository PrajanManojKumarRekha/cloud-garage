package com.garage.repositoryintegrationservice.shared.exceptions;

/**
 * Project Service could not answer an ownership check: it is down, too slow, or refused this
 * service's internal secret. Never carries the secret.
 */
public final class ProjectServiceUnavailableException extends RuntimeException {

  public ProjectServiceUnavailableException(String message, Throwable cause) {
    super(message, cause);
  }
}
