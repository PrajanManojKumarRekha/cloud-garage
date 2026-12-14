package com.garage.projectservice.getdatabasetable.service;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.DatabaseTableNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class GetDatabaseTableService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final DatabaseTableCrudRepository databaseTableRepository;

  public GetDatabaseTableService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository,
      DatabaseTableCrudRepository databaseTableRepository) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
    this.databaseTableRepository = databaseTableRepository;
  }

  @Transactional(readOnly = true)
  public DatabaseTableResponse get(
      UUID projectId, UUID componentId, UUID databaseTableId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ProjectComponent component =
        componentRepository
            .findByComponentIdAndProjectId(componentId, projectId)
            .orElseThrow(() -> new ComponentNotFoundException(componentId));

    if (!"database".equals(component.getComponentType())) {
      throw new InvalidRequestException(
          "Database tables can only be accessed for database components");
    }

    return databaseTableRepository
        .findByDatabaseTableIdAndDatabaseComponentId(databaseTableId, component.getComponentId())
        .map(DatabaseTableResponse::from)
        .orElseThrow(() -> new DatabaseTableNotFoundException(databaseTableId));
  }
}
