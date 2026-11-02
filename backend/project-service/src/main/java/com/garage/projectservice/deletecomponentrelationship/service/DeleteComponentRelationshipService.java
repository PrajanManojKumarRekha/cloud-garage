package com.garage.projectservice.deletecomponentrelationship.service;

import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentRelationshipNotFoundException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DeleteComponentRelationshipService {

  private final GetProjectRepository getProjectRepository;
  private final ComponentRelationshipCrudRepository relationshipRepository;

  public DeleteComponentRelationshipService(
      GetProjectRepository getProjectRepository,
      ComponentRelationshipCrudRepository relationshipRepository) {
    this.getProjectRepository = getProjectRepository;
    this.relationshipRepository = relationshipRepository;
  }

  @Transactional
  public void delete(UUID projectId, UUID relationshipId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ComponentRelationship relationship =
        relationshipRepository
            .findByRelationshipIdAndProjectId(relationshipId, projectId)
            .orElseThrow(() -> new ComponentRelationshipNotFoundException(relationshipId));

    relationshipRepository.delete(relationship);
  }
}
