package com.garage.projectservice.createproject.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.Locale;

public record CreateProjectRequest(
    @NotBlank @Size(max = 80) String name,
    @NotNull @Size(max = 500) String description,
    @NotNull @Pattern(regexp = "monolith|microservices|serverless|hybrid|unknown")
        String architectureType) {

  public CreateProjectRequest {
    name = name == null ? null : name.trim();
    description = description == null ? null : description.trim();
    architectureType =
        architectureType == null ? null : architectureType.trim().toLowerCase(Locale.ROOT);
  }
}
