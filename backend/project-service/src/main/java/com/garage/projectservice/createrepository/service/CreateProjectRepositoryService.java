package com.garage.projectservice.createrepository.service;

import com.garage.projectservice.api.dto.RepositoryResponse;
import com.garage.projectservice.createrepository.dto.CreateRepositoryRequest;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CreateProjectRepositoryService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectRepositoryCrudRepository repository;

  public CreateProjectRepositoryService(
      GetProjectRepository getProjectRepository, ProjectRepositoryCrudRepository repository) {
    this.getProjectRepository = getProjectRepository;
    this.repository = repository;
  }

  @Transactional
  public RepositoryResponse create(
      UUID projectId, UUID ownerUserId, CreateRepositoryRequest request) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    CodeRepository codeRepository =
        new CodeRepository(
            projectId,
            request.name(),
            request.repositoryUrl(),
            request.provider(),
            request.defaultBranch());
    return RepositoryResponse.from(repository.save(codeRepository));
  }
}
