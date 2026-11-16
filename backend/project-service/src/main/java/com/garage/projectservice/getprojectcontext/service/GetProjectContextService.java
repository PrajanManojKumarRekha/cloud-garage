package com.garage.projectservice.getprojectcontext.service;

import com.garage.projectservice.api.dto.ComponentRelationshipResponse;
import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.api.dto.EnvironmentResponse;
import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.metrics.ProjectContextMetrics;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextComponentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextEnvironmentRepository;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class GetProjectContextService {

  private final GetProjectRepository repository;
  private final GetProjectContextComponentRepository componentRepository;
  private final ComponentRelationshipCrudRepository relationshipRepository;
  private final GetProjectContextEnvironmentRepository environmentRepository;
  private final DatabaseTableCrudRepository databaseTableRepository;
  private final ProjectContextMetrics metrics;

  public GetProjectContextService(
      GetProjectRepository repository,
      GetProjectContextComponentRepository componentRepository,
      ComponentRelationshipCrudRepository relationshipRepository,
      GetProjectContextEnvironmentRepository environmentRepository,
      DatabaseTableCrudRepository databaseTableRepository,
      ProjectContextMetrics metrics) {
    this.repository = repository;
    this.componentRepository = componentRepository;
    this.relationshipRepository = relationshipRepository;
    this.environmentRepository = environmentRepository;
    this.databaseTableRepository = databaseTableRepository;
    this.metrics = metrics;
  }

  @Transactional(readOnly = true)
  public ProjectContextResponse get(UUID projectId, UUID ownerUserId) {
    return metrics.recordGet(
        () -> {
          var project =
              metrics.recordProjectLookup(
                  () ->
                      repository
                          .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
                          .orElseThrow(() -> new ProjectNotFoundException(projectId)));
          var components =
              metrics.recordComponents(() -> componentRepository.findAllByProjectId(projectId));
          var relationships =
              metrics
                  .recordRelationships(() -> relationshipRepository.findAllByProjectId(projectId))
                  .stream()
                  .map(ComponentRelationshipResponse::from)
                  .toList();
          var environments =
              metrics
                  .recordEnvironments(() -> environmentRepository.findAllByProjectId(projectId))
                  .stream()
                  .map(EnvironmentResponse::from)
                  .toList();
          var databaseComponentIds =
              components.stream()
                  .filter(component -> "database".equals(component.getComponentType()))
                  .map(com.garage.projectservice.domain.model.ProjectComponent::getComponentId)
                  .toList();
          var databaseMetadata =
              databaseComponentIds.isEmpty()
                  ? List.<DatabaseTableResponse>of()
                  : metrics
                      .recordDatabaseTables(
                          () ->
                              databaseTableRepository.findAllByDatabaseComponentIdIn(
                                  databaseComponentIds))
                      .stream()
                      .map(DatabaseTableResponse::from)
                      .toList();
          return new ProjectContextResponse(
              ProjectResponse.from(project),
              components.stream().map(ProjectComponentResponse::from).toList(),
              relationships,
              environments,
              databaseMetadata);
        });
  }
}
