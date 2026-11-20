package com.garage.projectservice.createdatabasetable.service;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.createdatabasetable.dto.CreateDatabaseTableRequest;
import com.garage.projectservice.domain.model.DatabaseColumn;
import com.garage.projectservice.domain.model.DatabaseForeignKey;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CreateDatabaseTableService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final DatabaseTableCrudRepository databaseTableRepository;
  private final ProjectContextCacheInvalidator cacheInvalidator;

  public CreateDatabaseTableService(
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
  public DatabaseTableResponse create(
      UUID projectId, UUID componentId, UUID ownerUserId, CreateDatabaseTableRequest request) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ProjectComponent component =
        componentRepository
            .findByComponentIdAndProjectId(componentId, projectId)
            .orElseThrow(() -> new ComponentNotFoundException(componentId));

    if (!"database".equals(component.getComponentType())) {
      throw new InvalidRequestException(
          "Database tables can only be created for database components");
    }

    DatabaseTable table =
        new DatabaseTable(
            component.getComponentId(),
            request.tableName(),
            request.schemaName(),
            request.description(),
            request.columns().stream()
                .map(
                    column ->
                        new DatabaseColumn(
                            column.name().trim(),
                            column.dataType().trim(),
                            column.nullable(),
                            column.primaryKey()))
                .toList(),
            request.foreignKeys().stream()
                .map(
                    key ->
                        new DatabaseForeignKey(
                            key.name(),
                            key.columns(),
                            key.referencedSchema(),
                            key.referencedTable(),
                            key.referencedColumns()))
                .toList());
    DatabaseTableResponse response =
        DatabaseTableResponse.from(databaseTableRepository.save(table));
    cacheInvalidator.invalidate(projectId);
    return response;
  }
}
