package com.garage.projectservice.createcomponent.service;

import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.createcomponent.dto.CreateProjectComponentRequest;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CreateProjectComponentService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final ProjectContextCacheInvalidator cacheInvalidator;

  public CreateProjectComponentService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository,
      ProjectContextCacheInvalidator cacheInvalidator) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
    this.cacheInvalidator = cacheInvalidator;
  }

  @Transactional
  public ProjectComponentResponse create(
      UUID projectId, UUID ownerUserId, CreateProjectComponentRequest request) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ProjectComponent component =
        new ProjectComponent(
            projectId,
            request.repositoryId(),
            request.name(),
            request.description(),
            request.componentType(),
            request.technology(),
            request.sourcePath());
    ProjectComponentResponse response =
        ProjectComponentResponse.from(componentRepository.save(component));
    cacheInvalidator.invalidate(projectId);
    return response;
  }
}
