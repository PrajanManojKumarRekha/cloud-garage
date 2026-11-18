package com.garage.projectservice.getprojectcontext.cache;

import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.cache.transaction.TransactionAwareCacheDecorator;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/**
 * Evicts {@link ProjectContextCache#NAME} after the surrounding database transaction commits.
 *
 * <p>Failed evictions are remembered so later reads skip Redis until a successful eviction clears
 * the project, preventing a recovered Redis from serving a value written before the failed
 * invalidation.
 */
@Component
public class ProjectContextCacheInvalidator {

  private static final Logger log = LoggerFactory.getLogger(ProjectContextCacheInvalidator.class);

  private final CacheManager cacheManager;
  private final ConcurrentMap<UUID, Boolean> untrustedProjects = new ConcurrentHashMap<>();

  public ProjectContextCacheInvalidator(CacheManager cacheManager) {
    this.cacheManager = cacheManager;
  }

  /** Schedules eviction after commit when a transaction is active; otherwise evicts immediately. */
  public void invalidate(UUID projectId) {
    if (projectId == null) {
      return;
    }
    if (TransactionSynchronizationManager.isSynchronizationActive()) {
      TransactionSynchronizationManager.registerSynchronization(
          new TransactionSynchronization() {
            @Override
            public void afterCommit() {
              evictNow(projectId);
            }
          });
      return;
    }
    evictNow(projectId);
  }

  /**
   * SpEL gate for {@code @Cacheable}: false forces a database load without reading or writing the
   * cache for projects whose last eviction failed.
   */
  public boolean isCacheTrusted(UUID projectId) {
    if (projectId == null || !untrustedProjects.containsKey(projectId)) {
      return true;
    }
    return evictNow(projectId);
  }

  boolean evictNow(UUID projectId) {
    Cache cache = unwrap(cacheManager.getCache(ProjectContextCache.NAME));
    if (cache == null) {
      untrustedProjects.remove(projectId);
      return true;
    }
    try {
      if (cache instanceof ProjectContextRedisCache redisCache) {
        redisCache.markInvalidated(projectId);
      }
      cache.evict(projectId);
      untrustedProjects.remove(projectId);
      return true;
    } catch (RuntimeException ex) {
      untrustedProjects.put(projectId, Boolean.TRUE);
      log.error(
          "Failed to invalidate project context cache for projectId={}; "
              + "caching stays disabled for this project until eviction succeeds",
          projectId,
          ex);
      return false;
    }
  }

  void markUntrusted(UUID projectId) {
    if (projectId != null) {
      untrustedProjects.put(projectId, Boolean.TRUE);
    }
  }

  boolean isUntrusted(UUID projectId) {
    return projectId != null && untrustedProjects.containsKey(projectId);
  }

  private static Cache unwrap(Cache cache) {
    if (cache instanceof TransactionAwareCacheDecorator decorator) {
      return decorator.getTargetCache();
    }
    return cache;
  }
}
