package com.garage.projectservice.listprojectcomponents.service;

import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ListProjectComponentsService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;

  public ListProjectComponentsService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
  }

  @Transactional(readOnly = true)
  public List<ProjectComponentResponse> list(UUID projectId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));
    return componentRepository.findAllByProjectIdOrderByNameAscComponentIdAsc(projectId).stream()
        .map(ProjectComponentResponse::from)
        .toList();
  }
}
