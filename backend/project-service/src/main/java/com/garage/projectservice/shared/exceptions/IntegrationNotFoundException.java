package com.garage.projectservice.shared.exceptions;

public final class IntegrationNotFoundException extends RuntimeException {

  public IntegrationNotFoundException() {
    super("No active integration was found for this project and provider");
  }
}
