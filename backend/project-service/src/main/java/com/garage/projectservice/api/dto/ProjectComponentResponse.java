package com.garage.projectservice.api.dto;

import com.garage.projectservice.domain.model.ProjectComponent;
import java.util.UUID;

public record ProjectComponentResponse(
    UUID id,
    UUID repositoryId,
    String name,
    String componentType,
    String description,
    String technology,
    String sourcePath) {

  public static ProjectComponentResponse from(ProjectComponent component) {
    return new ProjectComponentResponse(
        component.getComponentId(),
        component.getRepositoryId(),
        component.getName(),
        component.getComponentType(),
        component.getDescription(),
        component.getTechnology(),
        component.getSourcePath());
  }
}
