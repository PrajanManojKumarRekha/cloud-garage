package com.garage.projectservice.listdatabasetables.service;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ListDatabaseTablesService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final DatabaseTableCrudRepository databaseTableRepository;

  public ListDatabaseTablesService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository,
      DatabaseTableCrudRepository databaseTableRepository) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
    this.databaseTableRepository = databaseTableRepository;
  }

  @Transactional(readOnly = true)
  public List<DatabaseTableResponse> list(UUID projectId, UUID componentId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ProjectComponent component =
        componentRepository
            .findByComponentIdAndProjectId(componentId, projectId)
            .orElseThrow(() -> new ComponentNotFoundException(componentId));

    if (!"database".equals(component.getComponentType())) {
      throw new InvalidRequestException(
          "Database tables can only be listed for database components");
    }

    return databaseTableRepository
        .findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(
            component.getComponentId())
        .stream()
        .map(DatabaseTableResponse::from)
        .toList();
  }
}
