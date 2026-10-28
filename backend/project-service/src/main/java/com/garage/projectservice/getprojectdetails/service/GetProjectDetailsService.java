package com.garage.projectservice.getprojectdetails.service;

import com.garage.projectservice.api.dto.ComponentRelationshipResponse;
import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.api.dto.ProjectDetailsResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextComponentRepository;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class GetProjectDetailsService {

  private final GetProjectRepository repository;
  private final GetProjectContextComponentRepository componentRepository;
  private final ComponentRelationshipCrudRepository relationshipRepository;
  private final DatabaseTableCrudRepository databaseTableRepository;

  public GetProjectDetailsService(
      GetProjectRepository repository,
      GetProjectContextComponentRepository componentRepository,
      ComponentRelationshipCrudRepository relationshipRepository,
      DatabaseTableCrudRepository databaseTableRepository) {
    this.repository = repository;
    this.componentRepository = componentRepository;
    this.relationshipRepository = relationshipRepository;
    this.databaseTableRepository = databaseTableRepository;
  }

  @Transactional(readOnly = true)
  public ProjectDetailsResponse get(UUID projectId, UUID ownerUserId) {
    var project =
        repository
            .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
            .orElseThrow(() -> new ProjectNotFoundException(projectId));
    var components = componentRepository.findAllByProjectId(projectId);
    var relationships =
        relationshipRepository.findAllByProjectId(projectId).stream()
            .map(ComponentRelationshipResponse::from)
            .toList();
    var databaseComponentIds =
        components.stream()
            .filter(component -> "database".equals(component.getComponentType()))
            .map(com.garage.projectservice.domain.model.ProjectComponent::getComponentId)
            .toList();
    var databaseMetadata =
        databaseComponentIds.isEmpty()
            ? List.<DatabaseTableResponse>of()
            : databaseTableRepository.findAllByDatabaseComponentIdIn(databaseComponentIds).stream()
                .map(DatabaseTableResponse::from)
                .toList();
    return new ProjectDetailsResponse(
        ProjectResponse.from(project),
        components.stream().map(ProjectComponentResponse::from).toList(),
        relationships,
        databaseMetadata);
  }
}
