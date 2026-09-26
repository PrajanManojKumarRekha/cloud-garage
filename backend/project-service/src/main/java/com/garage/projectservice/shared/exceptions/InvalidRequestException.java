package com.garage.projectservice.shared.exceptions;

public final class InvalidRequestException extends RuntimeException {

  public InvalidRequestException(String message) {
    super(message);
  }
}
