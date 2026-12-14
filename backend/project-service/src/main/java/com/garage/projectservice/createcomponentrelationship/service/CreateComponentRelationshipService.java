package com.garage.projectservice.createcomponentrelationship.service;

import com.garage.projectservice.api.dto.ComponentRelationshipResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.createcomponentrelationship.dto.CreateComponentRelationshipRequest;
import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ComponentRelationshipAlreadyExistsException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CreateComponentRelationshipService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final ComponentRelationshipCrudRepository relationshipRepository;
  private final ProjectContextCacheInvalidator cacheInvalidator;

  public CreateComponentRelationshipService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository,
      ComponentRelationshipCrudRepository relationshipRepository,
      ProjectContextCacheInvalidator cacheInvalidator) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
    this.relationshipRepository = relationshipRepository;
    this.cacheInvalidator = cacheInvalidator;
  }

  @Transactional
  public ComponentRelationshipResponse create(
      UUID projectId, UUID ownerUserId, CreateComponentRelationshipRequest request) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    UUID sourceComponentId = request.sourceComponentId();
    UUID targetComponentId = request.targetComponentId();
    if (sourceComponentId.equals(targetComponentId)) {
      throw new InvalidRequestException("A component cannot have a relationship with itself");
    }

    componentRepository
        .findByComponentIdAndProjectId(sourceComponentId, projectId)
        .orElseThrow(() -> new ComponentNotFoundException(sourceComponentId));
    componentRepository
        .findByComponentIdAndProjectId(targetComponentId, projectId)
        .orElseThrow(() -> new ComponentNotFoundException(targetComponentId));

    if (relationshipRepository
        .existsByProjectIdAndSourceComponentIdAndTargetComponentIdAndRelationshipType(
            projectId, sourceComponentId, targetComponentId, request.relationshipType())) {
      throw new ComponentRelationshipAlreadyExistsException(
          sourceComponentId, targetComponentId, request.relationshipType());
    }

    ComponentRelationship relationship =
        new ComponentRelationship(
            projectId, sourceComponentId, targetComponentId, request.relationshipType());
    ComponentRelationshipResponse response =
        ComponentRelationshipResponse.from(relationshipRepository.save(relationship));
    cacheInvalidator.invalidate(projectId);
    return response;
  }
}
