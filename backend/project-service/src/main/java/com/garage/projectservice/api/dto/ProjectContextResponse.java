package com.garage.projectservice.api.dto;

import java.util.List;

public record ProjectContextResponse(
    ProjectResponse project,
    List<ProjectComponentResponse> components,
    List<ComponentRelationshipResponse> relationships,
    List<EnvironmentResponse> environments,
    List<DatabaseTableResponse> databaseMetadata) {}
