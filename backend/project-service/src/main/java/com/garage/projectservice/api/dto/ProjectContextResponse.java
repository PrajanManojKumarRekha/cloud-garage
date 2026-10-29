package com.garage.projectservice.api.dto;

import java.util.List;

public record ProjectContextResponse(
    ProjectResponse project,
    List<RepositoryResponse> repositories,
    List<ProjectComponentResponse> components,
    List<ComponentRelationshipResponse> relationships,
    List<EnvironmentResponse> environments,
    List<IntegrationResponse> integrations,
    List<DatabaseTableResponse> databaseMetadata) {
  // No additional record members.
}
