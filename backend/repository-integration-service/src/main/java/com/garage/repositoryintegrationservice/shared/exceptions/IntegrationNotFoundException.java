package com.garage.repositoryintegrationservice.shared.exceptions;

/** No active integration, or no stored credential, exists for the project and provider. */
public final class IntegrationNotFoundException extends RuntimeException {

  public IntegrationNotFoundException() {
    super("No active integration was found for this project and provider");
  }
}
