package com.garage.repositoryintegrationservice.api.dto;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import java.util.UUID;

public record LinkedRepositoryResponse(
    UUID id, String name, String url, String provider, String defaultBranch) {

  public static LinkedRepositoryResponse from(CodeRepository repository) {
    return new LinkedRepositoryResponse(
        repository.getRepositoryId(),
        repository.getName(),
        repository.getRepositoryUrl(),
        repository.getProvider().toValue(),
        repository.getDefaultBranch());
  }
}
