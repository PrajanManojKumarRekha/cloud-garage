package com.garage.projectservice.createrepository.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.Locale;

public record CreateRepositoryRequest(
    @NotBlank @Size(max = 255) String name,
    @NotBlank @Size(max = 2048) String repositoryUrl,
    @NotBlank @Pattern(regexp = "github|gitlab|bitbucket") String provider,
    @NotBlank @Size(max = 255) String defaultBranch) {

  public CreateRepositoryRequest {
    name = name == null ? null : name.trim();
    repositoryUrl = repositoryUrl == null ? null : repositoryUrl.trim();
    provider = provider == null ? null : provider.trim().toLowerCase(Locale.ROOT);
    defaultBranch =
        defaultBranch == null || defaultBranch.trim().isEmpty()
            ? defaultBranch == null ? "main" : defaultBranch.trim()
            : defaultBranch.trim();
  }
}
