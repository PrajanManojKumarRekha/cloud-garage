package com.garage.projectservice.shared.exceptions;

import java.util.UUID;

public final class ComponentRelationshipAlreadyExistsException extends RuntimeException {

  public ComponentRelationshipAlreadyExistsException(
      UUID sourceComponentId, UUID targetComponentId, String relationshipType) {
    super(
        "A "
            + relationshipType
            + " relationship from component "
            + sourceComponentId
            + " to component "
            + targetComponentId
            + " already exists");
  }
}
