package com.garage.projectservice.updateprojectcomponent.dto;

import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.Locale;
import java.util.UUID;
import tools.jackson.databind.annotation.JsonDeserialize;

@JsonDeserialize
public final class UpdateProjectComponentRequest {

  private UUID repositoryId;
  private String name;
  private String componentType;
  private String description;
  private String technology;
  private String sourcePath;
  private boolean repositoryIdPresent;
  private boolean namePresent;
  private boolean componentTypePresent;
  private boolean descriptionPresent;
  private boolean technologyPresent;
  private boolean sourcePathPresent;

  public UUID getRepositoryId() {
    return repositoryId;
  }

  public void setRepositoryId(UUID repositoryId) {
    repositoryIdPresent = true;
    this.repositoryId = repositoryId;
  }

  @Size(max = 255)
  public String getName() {
    return name;
  }

  public void setName(String name) {
    namePresent = true;
    this.name = trim(name);
  }

  @Size(max = 50)
  @Pattern(regexp = "service|frontend|gateway|worker|database|other")
  public String getComponentType() {
    return componentType;
  }

  public void setComponentType(String componentType) {
    componentTypePresent = true;
    this.componentType =
        componentType == null ? null : componentType.trim().toLowerCase(Locale.ROOT);
  }

  @Pattern(regexp = ".*\\S.*")
  public String getDescription() {
    return description;
  }

  public void setDescription(String description) {
    descriptionPresent = true;
    this.description = trim(description);
  }

  @Size(max = 100)
  @Pattern(regexp = ".*\\S.*")
  public String getTechnology() {
    return technology;
  }

  public void setTechnology(String technology) {
    technologyPresent = true;
    this.technology = trim(technology);
  }

  @Size(max = 1024)
  @Pattern(regexp = ".*\\S.*")
  public String getSourcePath() {
    return sourcePath;
  }

  public void setSourcePath(String sourcePath) {
    sourcePathPresent = true;
    this.sourcePath = trim(sourcePath);
  }

  public boolean isRepositoryIdPresent() {
    return repositoryIdPresent;
  }

  public boolean isNamePresent() {
    return namePresent;
  }

  public boolean isComponentTypePresent() {
    return componentTypePresent;
  }

  public boolean isDescriptionPresent() {
    return descriptionPresent;
  }

  public boolean isTechnologyPresent() {
    return technologyPresent;
  }

  public boolean isSourcePathPresent() {
    return sourcePathPresent;
  }

  @AssertTrue(message = "at least one field must be supplied")
  public boolean isAnyFieldPresent() {
    return repositoryIdPresent
        || namePresent
        || componentTypePresent
        || descriptionPresent
        || technologyPresent
        || sourcePathPresent;
  }

  @AssertTrue(message = "supplied fields must not be null")
  public boolean isSuppliedValuesValid() {
    return (!repositoryIdPresent || repositoryId != null)
        && (!namePresent || name != null && !name.isBlank())
        && (!componentTypePresent || componentType != null)
        && (!descriptionPresent || description != null)
        && (!technologyPresent || technology != null)
        && (!sourcePathPresent || sourcePath != null);
  }

  private static String trim(String value) {
    return value == null ? null : value.trim();
  }
}
