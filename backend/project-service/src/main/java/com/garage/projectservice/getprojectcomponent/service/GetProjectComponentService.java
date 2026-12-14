package com.garage.projectservice.getprojectcomponent.service;

import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class GetProjectComponentService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;

  public GetProjectComponentService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
  }

  @Transactional(readOnly = true)
  public ProjectComponentResponse get(UUID projectId, UUID componentId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));
    return componentRepository
        .findByComponentIdAndProjectId(componentId, projectId)
        .map(ProjectComponentResponse::from)
        .orElseThrow(() -> new ComponentNotFoundException(componentId));
  }
}
