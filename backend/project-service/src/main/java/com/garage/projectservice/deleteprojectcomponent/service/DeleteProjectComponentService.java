package com.garage.projectservice.deleteprojectcomponent.service;

import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.persistence.repository.ComponentEnvironmentCrudRepository;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentInUseException;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DeleteProjectComponentService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final ComponentRelationshipCrudRepository relationshipRepository;
  private final DatabaseTableCrudRepository databaseTableRepository;
  private final ComponentEnvironmentCrudRepository componentEnvironmentRepository;

  public DeleteProjectComponentService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository,
      ComponentRelationshipCrudRepository relationshipRepository,
      DatabaseTableCrudRepository databaseTableRepository,
      ComponentEnvironmentCrudRepository componentEnvironmentRepository) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
    this.relationshipRepository = relationshipRepository;
    this.databaseTableRepository = databaseTableRepository;
    this.componentEnvironmentRepository = componentEnvironmentRepository;
  }

  @Transactional
  public void delete(UUID projectId, UUID componentId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ProjectComponent component =
        componentRepository
            .findByComponentIdAndProjectId(componentId, projectId)
            .orElseThrow(() -> new ComponentNotFoundException(componentId));

    if (relationshipRepository.existsByProjectIdAndSourceComponentId(projectId, componentId)
        || relationshipRepository.existsByProjectIdAndTargetComponentId(projectId, componentId)
        || databaseTableRepository.existsByDatabaseComponentId(componentId)
        || componentEnvironmentRepository.existsByComponentId(componentId)) {
      throw new ComponentInUseException(componentId);
    }

    componentRepository.delete(component);
  }
}
