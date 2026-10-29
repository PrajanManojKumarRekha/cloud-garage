package com.garage.projectservice.shared.exceptions;

import java.util.UUID;

public final class ComponentInUseException extends RuntimeException {

  public ComponentInUseException(UUID componentId) {
    super("Component " + componentId + " is referenced by project data");
  }
}
