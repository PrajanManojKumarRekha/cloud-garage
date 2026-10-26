package com.garage.userservice.shared.exceptions;

public final class ProfileClaimsRequiredException extends RuntimeException {

  public ProfileClaimsRequiredException() {
    super("Verified email and profile claims are required to create a Garage account");
  }
}
