package com.garage.projectservice.createcomponentrelationship.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import java.util.Locale;
import java.util.UUID;

public record CreateComponentRelationshipRequest(
    @NotNull UUID sourceComponentId,
    @NotNull UUID targetComponentId,
    @NotBlank @Pattern(regexp = "CALLS|DEPENDS_ON|READS_FROM|WRITES_TO|PUBLISHES_TO|SUBSCRIBES_TO")
        String relationshipType) {

  public CreateComponentRelationshipRequest {
    relationshipType =
        relationshipType == null ? null : relationshipType.trim().toUpperCase(Locale.ROOT);
  }
}
