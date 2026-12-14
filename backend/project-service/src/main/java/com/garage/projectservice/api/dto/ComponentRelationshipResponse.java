package com.garage.projectservice.api.dto;

import com.garage.projectservice.domain.model.ComponentRelationship;
import java.util.UUID;

public record ComponentRelationshipResponse(
    UUID id, UUID sourceComponentId, UUID targetComponentId, String relationshipType) {

  public static ComponentRelationshipResponse from(ComponentRelationship relationship) {
    return new ComponentRelationshipResponse(
        relationship.getRelationshipId(),
        relationship.getSourceComponentId(),
        relationship.getTargetComponentId(),
        relationship.getRelationshipType());
  }
}
