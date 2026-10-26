package com.garage.projectservice.deleterepository.service;

import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.deleterepository.repository.DeleteProjectRepositoryComponentRepository;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryInUseException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DeleteProjectRepositoryService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectRepositoryCrudRepository repository;
  private final DeleteProjectRepositoryComponentRepository componentRepository;

  public DeleteProjectRepositoryService(
      GetProjectRepository getProjectRepository,
      ProjectRepositoryCrudRepository repository,
      DeleteProjectRepositoryComponentRepository componentRepository) {
    this.getProjectRepository = getProjectRepository;
    this.repository = repository;
    this.componentRepository = componentRepository;
  }

  @Transactional
  public void delete(UUID projectId, UUID repositoryId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));
    var codeRepository =
        repository
            .findByRepositoryIdAndProjectId(repositoryId, projectId)
            .orElseThrow(() -> new RepositoryNotFoundException(repositoryId));
    if (componentRepository.existsByRepositoryId(repositoryId)) {
      throw new RepositoryInUseException(repositoryId);
    }
    repository.delete(codeRepository);
  }
}
