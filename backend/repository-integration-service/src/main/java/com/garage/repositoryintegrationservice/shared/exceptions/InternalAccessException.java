package com.garage.repositoryintegrationservice.shared.exceptions;

import org.springframework.http.HttpStatus;

/** A call to an /internal endpoint was refused because of the shared secret. */
public final class InternalAccessException extends RuntimeException {

  private final HttpStatus status;

  private InternalAccessException(HttpStatus status, String message) {
    super(message);
    this.status = status;
  }

  /** The secret is missing or wrong. */
  public static InternalAccessException denied() {
    return new InternalAccessException(
        HttpStatus.UNAUTHORIZED, "A valid internal access secret is required");
  }

  /** This service has no secret configured, so internal access is switched off. */
  public static InternalAccessException notConfigured() {
    return new InternalAccessException(
        HttpStatus.SERVICE_UNAVAILABLE, "Internal access is not configured on this service");
  }

  public HttpStatus status() {
    return status;
  }
}
