package com.garage.projectservice.getprojectrepository.service;

import com.garage.projectservice.api.dto.RepositoryResponse;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class GetProjectRepositoryService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectRepositoryCrudRepository repository;

  public GetProjectRepositoryService(
      GetProjectRepository getProjectRepository, ProjectRepositoryCrudRepository repository) {
    this.getProjectRepository = getProjectRepository;
    this.repository = repository;
  }

  @Transactional(readOnly = true)
  public RepositoryResponse get(UUID projectId, UUID repositoryId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));
    return repository
        .findByRepositoryIdAndProjectId(repositoryId, projectId)
        .map(RepositoryResponse::from)
        .orElseThrow(() -> new RepositoryNotFoundException(repositoryId));
  }
}
