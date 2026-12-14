package com.garage.projectservice.deletedatabasetable.service;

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
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DeleteDatabaseTableService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectComponentCrudRepository componentRepository;
  private final DatabaseTableCrudRepository databaseTableRepository;
  private final ProjectContextCacheInvalidator cacheInvalidator;

  public DeleteDatabaseTableService(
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
  public void delete(UUID projectId, UUID componentId, UUID databaseTableId, UUID ownerUserId) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    ProjectComponent component =
        componentRepository
            .findByComponentIdAndProjectId(componentId, projectId)
            .orElseThrow(() -> new ComponentNotFoundException(componentId));

    if (!"database".equals(component.getComponentType())) {
      throw new InvalidRequestException(
          "Database tables can only be deleted from database components");
    }

    DatabaseTable table =
        databaseTableRepository
            .findByDatabaseTableIdAndDatabaseComponentId(
                databaseTableId, component.getComponentId())
            .orElseThrow(() -> new DatabaseTableNotFoundException(databaseTableId));
    databaseTableRepository.delete(table);
    cacheInvalidator.invalidate(projectId);
  }
}
