package com.garage.projectservice.shared.exceptions;

import java.util.UUID;

public final class ComponentRelationshipNotFoundException extends RuntimeException {

  public ComponentRelationshipNotFoundException(UUID relationshipId) {
    super("Component relationship " + relationshipId + " was not found");
  }
}
