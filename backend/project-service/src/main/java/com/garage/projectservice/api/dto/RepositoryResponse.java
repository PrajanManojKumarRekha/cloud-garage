package com.garage.projectservice.api.dto;

import com.garage.projectservice.domain.model.CodeRepository;
import java.util.UUID;

public record RepositoryResponse(
    UUID id, String name, String repositoryUrl, String provider, String defaultBranch) {

  public static RepositoryResponse from(CodeRepository repository) {
    return new RepositoryResponse(
        repository.getRepositoryId(),
        repository.getName(),
        repository.getRepositoryUrl(),
        repository.getProvider(),
        repository.getDefaultBranch());
  }
}
