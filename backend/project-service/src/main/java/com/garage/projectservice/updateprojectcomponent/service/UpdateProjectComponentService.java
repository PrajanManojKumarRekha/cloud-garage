package com.garage.projectservice.updateprojectcomponent.service;

import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.updateprojectcomponent.dto.UpdateProjectComponentRequest;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class UpdateProjectComponentService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final ProjectContextCacheInvalidator cacheInvalidator;

  public UpdateProjectComponentService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository,
      ProjectContextCacheInvalidator cacheInvalidator) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
    this.cacheInvalidator = cacheInvalidator;
  }

  @Transactional
  public ProjectComponentResponse update(
      UUID projectId, UUID componentId, UUID ownerUserId, UpdateProjectComponentRequest request) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ProjectComponent component =
        componentRepository
            .findByComponentIdAndProjectId(componentId, projectId)
            .orElseThrow(() -> new ComponentNotFoundException(componentId));

    if (request.isRepositoryIdPresent()) {
      component.assignRepository(request.getRepositoryId());
    }

    component.update(
        request.isNamePresent() ? request.getName() : component.getName(),
        request.isDescriptionPresent() ? request.getDescription() : component.getDescription(),
        request.isComponentTypePresent()
            ? request.getComponentType()
            : component.getComponentType(),
        request.isTechnologyPresent() ? request.getTechnology() : component.getTechnology(),
        request.isSourcePathPresent() ? request.getSourcePath() : component.getSourcePath());
    ProjectComponentResponse response =
        ProjectComponentResponse.from(componentRepository.save(component));
    cacheInvalidator.invalidate(projectId);
    return response;
  }
}
