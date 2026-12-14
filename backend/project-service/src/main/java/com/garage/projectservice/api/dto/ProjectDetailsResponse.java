package com.garage.projectservice.api.dto;

import java.util.List;

public record ProjectDetailsResponse(
    ProjectResponse project,
    List<ProjectComponentResponse> components,
    List<ComponentRelationshipResponse> relationships,
    List<DatabaseTableResponse> databaseMetadata) {
  // No additional record members.
}
