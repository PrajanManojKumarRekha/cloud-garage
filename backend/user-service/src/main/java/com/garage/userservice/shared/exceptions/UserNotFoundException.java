package com.garage.userservice.shared.exceptions;

public final class UserNotFoundException extends RuntimeException {

  public UserNotFoundException() {
    super("No Garage account exists for this authenticated identity");
  }
}
