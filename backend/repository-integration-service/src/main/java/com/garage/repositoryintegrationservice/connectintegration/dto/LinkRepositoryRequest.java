package com.garage.repositoryintegrationservice.connectintegration.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/**
 * A repository written as owner/repository, or workspace/repository for Bitbucket, and optionally
 * the branch diagnoses read; without one, the repository's own default branch is used.
 */
public record LinkRepositoryRequest(
    @NotBlank
        @Size(max = 200)
        @Pattern(
            regexp = "(?!\\.\\.?/)[\\w.-]+/(?!\\.\\.?$)[\\w.-]+",
            message = "must be in the form owner/repository")
        String fullName,
    @Size(max = 255)
        @Pattern(
            regexp = "(?!-)(?!.*\\.\\.)[A-Za-z0-9._/-]+",
            message = "must be a branch name without spaces, .. or a leading -")
        String branch) {

  /** Links the repository on its own default branch. */
  public LinkRepositoryRequest(String fullName) {
    this(fullName, null);
  }

  public String owner() {
    return fullName.substring(0, fullName.indexOf('/'));
  }

  public String repo() {
    return fullName.substring(fullName.indexOf('/') + 1);
  }
}
