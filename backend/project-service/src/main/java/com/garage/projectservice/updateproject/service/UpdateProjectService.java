package com.garage.projectservice.updateproject.service;

import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.updateproject.dto.UpdateProjectRequest;
import com.garage.projectservice.updateproject.repository.UpdateProjectRepository;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class UpdateProjectService {

  private final UpdateProjectRepository repository;
  private final ProjectContextCacheInvalidator cacheInvalidator;

  public UpdateProjectService(
      UpdateProjectRepository repository, ProjectContextCacheInvalidator cacheInvalidator) {
    this.repository = repository;
    this.cacheInvalidator = cacheInvalidator;
  }

  @Transactional
  public ProjectResponse update(UUID projectId, UUID ownerUserId, UpdateProjectRequest request) {
    Project project =
        repository
            .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
            .orElseThrow(() -> new ProjectNotFoundException(projectId));
    project.update(
        request.isNamePresent() ? request.getName() : project.getName(),
        request.isDescriptionPresent() ? request.getDescription() : project.getDescription(),
        request.isArchitectureTypePresent()
            ? ArchitectureType.fromValue(request.getArchitectureType())
            : project.getArchitectureType());
    ProjectResponse response = ProjectResponse.from(repository.save(project));
    cacheInvalidator.invalidate(projectId);
    return response;
  }
}
