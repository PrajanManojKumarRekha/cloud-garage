package com.garage.projectservice.getprojectcontext.service;

import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.canaccessproject.repository.CanAccessProjectRepository;
import com.garage.projectservice.getprojectcontext.metrics.ProjectContextMetrics;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;

/**
 * Authorizes the caller, then serves the project context from {@link
 * GetProjectContextCacheService}.
 *
 * <p>Deliberately not transactional: the ownership check must run on cache hits too, and the
 * context transaction belongs to the cache service so it only begins on a cache miss.
 */
@Service
public class GetProjectContextService {

  private final CanAccessProjectRepository accessRepository;
  private final GetProjectContextCacheService cacheService;
  private final ProjectContextMetrics metrics;

  public GetProjectContextService(
      CanAccessProjectRepository accessRepository,
      GetProjectContextCacheService cacheService,
      ProjectContextMetrics metrics) {
    this.accessRepository = accessRepository;
    this.cacheService = cacheService;
    this.metrics = metrics;
  }

  public ProjectContextResponse get(UUID projectId, UUID ownerUserId) {
    return metrics.recordGet(
        () -> {
          boolean owned =
              metrics.recordProjectLookup(
                  () ->
                      accessRepository.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(
                          projectId, ownerUserId));
          if (!owned) {
            throw new ProjectNotFoundException(projectId);
          }
          return cacheService.load(projectId);
        });
  }
}
