package com.garage.projectservice.updateproject.dto;

import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import tools.jackson.databind.annotation.JsonDeserialize;

@JsonDeserialize
public final class UpdateProjectRequest {

  private String name;
  private String description;
  private String architectureType;
  private boolean namePresent;
  private boolean descriptionPresent;
  private boolean architectureTypePresent;

  @Size(max = 80)
  public String getName() {
    return name;
  }

  public void setName(String name) {
    this.namePresent = true;
    this.name = name;
  }

  @Size(max = 500)
  public String getDescription() {
    return description;
  }

  public void setDescription(String description) {
    this.descriptionPresent = true;
    this.description = description;
  }

  @Pattern(regexp = "monolith|microservices|serverless|hybrid|unknown")
  public String getArchitectureType() {
    return architectureType;
  }

  public void setArchitectureType(String architectureType) {
    this.architectureTypePresent = true;
    this.architectureType = architectureType;
  }

  public boolean isNamePresent() {
    return namePresent;
  }

  public boolean isDescriptionPresent() {
    return descriptionPresent;
  }

  public boolean isArchitectureTypePresent() {
    return architectureTypePresent;
  }

  @AssertTrue(message = "at least one field must be supplied")
  public boolean isAnyFieldPresent() {
    return namePresent || descriptionPresent || architectureTypePresent;
  }

  @AssertTrue(message = "supplied fields must not be null and name must not be blank")
  public boolean isSuppliedValuesValid() {
    return (!namePresent || (name != null && !name.isBlank()))
        && (!descriptionPresent || description != null)
        && (!architectureTypePresent || architectureType != null);
  }
}
