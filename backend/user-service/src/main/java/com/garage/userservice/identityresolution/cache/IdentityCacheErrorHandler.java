package com.garage.userservice.identityresolution.cache;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cache.Cache;
import org.springframework.cache.interceptor.CacheErrorHandler;

/** Allows cache reads and writes to fall back to PostgreSQL when Redis is unavailable. */
public class IdentityCacheErrorHandler implements CacheErrorHandler {

  private static final Logger log = LoggerFactory.getLogger(IdentityCacheErrorHandler.class);
  private final IdentityCacheInvalidator invalidator;

  public IdentityCacheErrorHandler(IdentityCacheInvalidator invalidator) {
    this.invalidator = invalidator;
  }

  @Override
  public void handleCacheGetError(RuntimeException exception, Cache cache, Object key) {
    log.warn(
        "Identity cache get failed for cache={} key={}; serving from PostgreSQL",
        cache.getName(),
        key,
        exception);
  }

  @Override
  public void handleCachePutError(
      RuntimeException exception, Cache cache, Object key, Object value) {
    log.warn(
        "Identity cache put failed for cache={} key={}; response still returned from PostgreSQL",
        cache.getName(),
        key,
        exception);
  }

  @Override
  public void handleCacheEvictError(RuntimeException exception, Cache cache, Object key) {
    invalidator.markUntrusted(key);
    log.error(
        "Identity cache eviction failed for cache={} key={}; PostgreSQL will be used until eviction succeeds",
        cache.getName(),
        key,
        exception);
  }

  @Override
  public void handleCacheClearError(RuntimeException exception, Cache cache) {
    log.error("Identity cache clear failed for cache={}", cache.getName(), exception);
    throw exception;
  }
}
