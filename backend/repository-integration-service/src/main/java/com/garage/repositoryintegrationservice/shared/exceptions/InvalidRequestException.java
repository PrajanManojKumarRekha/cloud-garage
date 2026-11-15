package com.garage.repositoryintegrationservice.shared.exceptions;

/** The caller sent something this service cannot act on. Safe to show to the user. */
public final class InvalidRequestException extends RuntimeException {

  public InvalidRequestException(String message) {
    super(message);
  }
}
