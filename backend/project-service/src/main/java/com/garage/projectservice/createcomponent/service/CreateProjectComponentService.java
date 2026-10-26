package com.garage.projectservice.createcomponent.service;

import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.createcomponent.dto.CreateProjectComponentRequest;
import com.garage.projectservice.createcomponent.repository.CreateProjectComponentRepository;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CreateProjectComponentService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectRepositoryCrudRepository projectRepositoryCrudRepository;
  private final CreateProjectComponentRepository componentRepository;

  public CreateProjectComponentService(
      GetProjectRepository getProjectRepository,
      ProjectRepositoryCrudRepository projectRepositoryCrudRepository,
      CreateProjectComponentRepository componentRepository) {
    this.getProjectRepository = getProjectRepository;
    this.projectRepositoryCrudRepository = projectRepositoryCrudRepository;
    this.componentRepository = componentRepository;
  }

  @Transactional
  public ProjectComponentResponse create(
      UUID projectId, UUID ownerUserId, CreateProjectComponentRequest request) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    if (request.repositoryId() != null) {
      projectRepositoryCrudRepository
          .findByRepositoryIdAndProjectId(request.repositoryId(), projectId)
          .orElseThrow(() -> new RepositoryNotFoundException(request.repositoryId()));
    }

    ProjectComponent component =
        new ProjectComponent(
            projectId,
            request.repositoryId(),
            request.name(),
            request.description(),
            request.componentType(),
            request.technology(),
            request.sourcePath());
    return ProjectComponentResponse.from(componentRepository.save(component));
  }
}
