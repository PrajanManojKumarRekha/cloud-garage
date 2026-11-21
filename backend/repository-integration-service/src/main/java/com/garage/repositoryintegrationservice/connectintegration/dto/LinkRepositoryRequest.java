package com.garage.repositoryintegrationservice.connectintegration.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** A repository written as owner/repository, or workspace/repository for Bitbucket. */
public record LinkRepositoryRequest(
    @NotBlank
        @Size(max = 200)
        @Pattern(
            regexp = "(?!\\.\\.?/)[\\w.-]+/(?!\\.\\.?$)[\\w.-]+",
            message = "must be in the form owner/repository")
        String fullName) {

  public String owner() {
    return fullName.substring(0, fullName.indexOf('/'));
  }

  public String repo() {
    return fullName.substring(fullName.indexOf('/') + 1);
  }
}
