package com.garage.projectservice.getprojectcontext.cache;

import java.util.Map;
import org.springframework.data.redis.cache.RedisCache;
import org.springframework.data.redis.cache.RedisCacheConfiguration;
import org.springframework.data.redis.cache.RedisCacheManager;
import org.springframework.data.redis.cache.RedisCacheWriter;

/**
 * Creates only the {@link ProjectContextCache#NAME} cache, backed by {@link
 * ProjectContextRedisCache}.
 */
class ProjectContextRedisCacheManager extends RedisCacheManager {

  private final RedisCacheWriter cacheWriter;

  ProjectContextRedisCacheManager(
      RedisCacheWriter cacheWriter, RedisCacheConfiguration projectContextConfiguration) {
    super(
        cacheWriter,
        projectContextConfiguration,
        false,
        Map.of(ProjectContextCache.NAME, projectContextConfiguration));
    this.cacheWriter = cacheWriter;
  }

  @Override
  protected RedisCache createRedisCache(String name, RedisCacheConfiguration cacheConfiguration) {
    return new ProjectContextRedisCache(name, cacheWriter, cacheConfiguration);
  }
}
