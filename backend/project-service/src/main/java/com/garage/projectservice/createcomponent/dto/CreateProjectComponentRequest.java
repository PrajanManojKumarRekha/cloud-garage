package com.garage.projectservice.createcomponent.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.Locale;
import java.util.UUID;

public record CreateProjectComponentRequest(
    UUID repositoryId,
    @NotBlank @Size(max = 255) String name,
    @NotBlank @Size(max = 50) @Pattern(regexp = "service|frontend|gateway|worker|database|other")
        String componentType,
    @Pattern(regexp = ".*\\S.*") String description,
    @Size(max = 100) @Pattern(regexp = ".*\\S.*") String technology,
    @Size(max = 1024) @Pattern(regexp = ".*\\S.*") String sourcePath) {

  public CreateProjectComponentRequest {
    name = name == null ? null : name.trim();
    componentType = componentType == null ? null : componentType.trim().toLowerCase(Locale.ROOT);
    description = trimOptional(description);
    technology = trimOptional(technology);
    sourcePath = trimOptional(sourcePath);
  }

  private static String trimOptional(String value) {
    return value == null ? null : value.trim();
  }
}
