package com.garage.projectservice.updatedatabasetable.service;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.DatabaseTableNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.updatedatabasetable.dto.UpdateDatabaseTableRequest;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class UpdateDatabaseTableService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final DatabaseTableCrudRepository databaseTableRepository;
  private final ProjectContextCacheInvalidator cacheInvalidator;

  public UpdateDatabaseTableService(
      GetProjectRepository getProjectRepository,
      ProjectComponentCrudRepository componentRepository,
      DatabaseTableCrudRepository databaseTableRepository,
      ProjectContextCacheInvalidator cacheInvalidator) {
    this.getProjectRepository = getProjectRepository;
    this.componentRepository = componentRepository;
    this.databaseTableRepository = databaseTableRepository;
    this.cacheInvalidator = cacheInvalidator;
  }

  @Transactional
  public DatabaseTableResponse update(
      UUID projectId,
      UUID componentId,
      UUID databaseTableId,
      UUID ownerUserId,
      UpdateDatabaseTableRequest request) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ProjectComponent component =
        componentRepository
            .findByComponentIdAndProjectId(componentId, projectId)
            .orElseThrow(() -> new ComponentNotFoundException(componentId));

    if (!"database".equals(component.getComponentType())) {
      throw new InvalidRequestException(
          "Database tables can only be updated for database components");
    }

    DatabaseTable table =
        databaseTableRepository
            .findByDatabaseTableIdAndDatabaseComponentId(
                databaseTableId, component.getComponentId())
            .orElseThrow(() -> new DatabaseTableNotFoundException(databaseTableId));

    table.update(
        request.isTableNamePresent() ? request.getTableName() : table.getTableName(),
        request.isSchemaNamePresent() ? request.getSchemaName() : table.getSchemaName(),
        request.isDescriptionPresent() ? request.getDescription() : table.getDescription());
    DatabaseTableResponse response =
        DatabaseTableResponse.from(databaseTableRepository.save(table));
    cacheInvalidator.invalidate(projectId);
    return response;
  }
}
