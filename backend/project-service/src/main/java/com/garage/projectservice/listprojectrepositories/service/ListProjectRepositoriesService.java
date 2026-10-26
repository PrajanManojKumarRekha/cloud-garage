package com.garage.projectservice.listprojectrepositories.service;

import com.garage.projectservice.api.dto.RepositoryResponse;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ListProjectRepositoriesService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectRepositoryCrudRepository repository;

  public ListProjectRepositoriesService(
      GetProjectRepository getProjectRepository, ProjectRepositoryCrudRepository repository) {
    this.getProjectRepository = getProjectRepository;
    this.repository = repository;
  }

  @Transactional(readOnly = true)
  public List<RepositoryResponse> list(UUID projectId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));
    return repository.findAllByProjectIdOrderByNameAscRepositoryIdAsc(projectId).stream()
        .map(RepositoryResponse::from)
        .toList();
  }
}
