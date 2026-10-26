package com.garage.projectservice.api.dto;

import java.util.UUID;

public record ComponentRelationshipResponse(
    UUID id, UUID sourceComponentId, UUID targetComponentId, String relationshipType) {}
