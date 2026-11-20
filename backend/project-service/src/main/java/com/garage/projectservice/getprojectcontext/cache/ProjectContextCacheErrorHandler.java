package com.garage.projectservice.getprojectcontext.cache;

import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cache.Cache;
import org.springframework.cache.interceptor.CacheErrorHandler;

/**
 * Keeps Redis optional: get/put failures fall through to PostgreSQL. Eviction failures mark the
 * project untrusted so a recovered Redis cannot serve a pre-invalidation entry.
 */
public class ProjectContextCacheErrorHandler implements CacheErrorHandler {

  private static final Logger log = LoggerFactory.getLogger(ProjectContextCacheErrorHandler.class);

  private final ProjectContextCacheInvalidator invalidator;

  public ProjectContextCacheErrorHandler(ProjectContextCacheInvalidator invalidator) {
    this.invalidator = invalidator;
  }

  @Override
  public void handleCacheGetError(RuntimeException exception, Cache cache, Object key) {
    log.warn(
        "Project context cache get failed for cache={} key={}; serving from PostgreSQL",
        cache.getName(),
        key,
        exception);
  }

  @Override
  public void handleCachePutError(
      RuntimeException exception, Cache cache, Object key, Object value) {
    log.warn(
        "Project context cache put failed for cache={} key={}; response still returned from PostgreSQL",
        cache.getName(),
        key,
        exception);
  }

  @Override
  public void handleCacheEvictError(RuntimeException exception, Cache cache, Object key) {
    UUID projectId = asProjectId(key);
    invalidator.markUntrusted(projectId);
    log.error(
        "Project context cache evict failed for cache={} key={}; "
            + "caching disabled for this project until eviction succeeds",
        cache.getName(),
        key,
        exception);
  }

  @Override
  public void handleCacheClearError(RuntimeException exception, Cache cache) {
    log.error("Project context cache clear failed for cache={}", cache.getName(), exception);
  }

  private static UUID asProjectId(Object key) {
    if (key instanceof UUID uuid) {
      return uuid;
    }
    if (key instanceof String text) {
      try {
        return UUID.fromString(text);
      } catch (IllegalArgumentException ignored) {
        return null;
      }
    }
    return null;
  }
}
