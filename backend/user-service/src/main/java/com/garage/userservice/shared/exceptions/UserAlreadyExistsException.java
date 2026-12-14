package com.garage.userservice.shared.exceptions;

public final class UserAlreadyExistsException extends RuntimeException {

  public UserAlreadyExistsException() {
    super("A user already exists for this authenticated identity");
  }

  public UserAlreadyExistsException(Throwable cause) {
    super("A user already exists for this authenticated identity", cause);
  }
}
