package com.garage.projectservice.shared.exceptions;

import java.util.UUID;

public final class ComponentNotFoundException extends RuntimeException {

  public ComponentNotFoundException(UUID componentId) {
    super("Component " + componentId + " was not found");
  }
}
