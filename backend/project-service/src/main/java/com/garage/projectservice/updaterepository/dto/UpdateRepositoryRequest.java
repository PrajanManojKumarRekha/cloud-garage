package com.garage.projectservice.updaterepository.dto;

import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Size;
import tools.jackson.databind.annotation.JsonDeserialize;

@JsonDeserialize
public final class UpdateRepositoryRequest {

  private String name;
  private String repositoryUrl;
  private String defaultBranch;
  private boolean namePresent;
  private boolean repositoryUrlPresent;
  private boolean defaultBranchPresent;

  @Size(max = 255)
  public String getName() {
    return name;
  }

  public void setName(String name) {
    namePresent = true;
    this.name = trim(name);
  }

  @Size(max = 2048)
  public String getRepositoryUrl() {
    return repositoryUrl;
  }

  public void setRepositoryUrl(String repositoryUrl) {
    repositoryUrlPresent = true;
    this.repositoryUrl = trim(repositoryUrl);
  }

  @Size(max = 255)
  public String getDefaultBranch() {
    return defaultBranch;
  }

  public void setDefaultBranch(String defaultBranch) {
    defaultBranchPresent = true;
    this.defaultBranch = trim(defaultBranch);
  }

  public boolean isNamePresent() {
    return namePresent;
  }

  public boolean isRepositoryUrlPresent() {
    return repositoryUrlPresent;
  }

  public boolean isDefaultBranchPresent() {
    return defaultBranchPresent;
  }

  @AssertTrue(message = "at least one field must be supplied")
  public boolean isAnyFieldPresent() {
    return namePresent || repositoryUrlPresent || defaultBranchPresent;
  }

  @AssertTrue(message = "supplied fields must not be null or blank")
  public boolean isSuppliedValuesValid() {
    return (!namePresent || isNonBlank(name))
        && (!repositoryUrlPresent || isNonBlank(repositoryUrl))
        && (!defaultBranchPresent || isNonBlank(defaultBranch));
  }

  private static String trim(String value) {
    return value == null ? null : value.trim();
  }

  private static boolean isNonBlank(String value) {
    return value != null && !value.isBlank();
  }
}
