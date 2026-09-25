package com.garage.projectservice.api.dto;

import com.garage.projectservice.domain.model.Project;
import java.util.UUID;

public record ProjectResponse(UUID id, String name, String description, String architectureType) {

  public static ProjectResponse from(Project project) {
    return new ProjectResponse(
        project.getProjectId(),
        project.getName(),
        project.getDescription(),
        project.getArchitectureType().toValue());
  }
}
