package com.garage.repositoryintegrationservice.listrepositories.dto;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import java.util.List;
import java.util.UUID;

/**
 * The repositories linked to a project. Each entry has the same fields Project Service's context
 * used to return under {@code repositories}, so the Diagnosis Service can read them unchanged.
 */
public record LinkedRepositoriesResponse(List<LinkedRepository> repositories) {

  public record LinkedRepository(
      UUID id, String name, String repositoryUrl, String provider, String defaultBranch) {

    public static LinkedRepository from(CodeRepository repository) {
      return new LinkedRepository(
          repository.getRepositoryId(),
          repository.getName(),
          repository.getRepositoryUrl(),
          repository.getProvider().toValue(),
          repository.getDefaultBranch());
    }
  }
}
