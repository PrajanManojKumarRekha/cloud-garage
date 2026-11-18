package com.garage.projectservice.config;

import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheErrorHandler;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.cache.autoconfigure.CacheProperties;
import org.springframework.boot.cache.autoconfigure.RedisCacheManagerBuilderCustomizer;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.cache.annotation.CachingConfigurer;
import org.springframework.cache.annotation.EnableCaching;
import org.springframework.cache.interceptor.CacheErrorHandler;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;
import org.springframework.data.redis.cache.RedisCacheConfiguration;
import org.springframework.data.redis.serializer.JacksonJsonRedisSerializer;
import org.springframework.data.redis.serializer.RedisSerializationContext.SerializationPair;
import tools.jackson.databind.json.JsonMapper;

/**
 * Application-wide Spring Cache setup for Redis.
 *
 * <p>TTL, cache names, null-value policy, and statistics come from {@code spring.cache.*} in
 * {@code application.yml}. This class only adds JSON value serialization for {@link
 * ProjectContextResponse}, enables transaction-aware caches, and wires {@link CacheErrorHandler}
 * for Redis failures.
 *
 * <p>Caching advice is ordered ahead of transaction advice so {@code @Cacheable} on {@code
 * GetProjectContextCacheService} checks Redis before a read-only transaction begins. Evictions are
 * scheduled after commit by {@link ProjectContextCacheInvalidator}, not via {@code @CacheEvict}.
 *
 * <p><strong>Consistency:</strong> cache keys are project IDs only (shared across owners).
 * Ownership is always checked outside the cache. Failed evictions mark a project untrusted until
 * Redis eviction succeeds. Concurrent misses without {@code sync=true} may populate Redis more than
 * once; another instance may briefly serve a pre-invalidation entry until TTL or eviction.
 */
@Configuration(proxyBeanMethods = false)
@EnableCaching(order = Ordered.LOWEST_PRECEDENCE - 1)
@EnableConfigurationProperties(CacheProperties.class)
public class CacheConfiguration {

  /** Must match {@code spring.cache.cache-names} and {@code @Cacheable} on the context loader. */
  public static final String PROJECT_CONTEXT_CACHE_NAME = "project-context";

  /**
   * Picked up by Boot's {@code RedisCacheConfiguration#determineConfiguration} for cache defaults
   * (TTL and key prefix still come from {@link CacheProperties} here so YAML remains authoritative).
   */
  @Bean
  @ConditionalOnProperty(
      name = "spring.cache.type",
      havingValue = "redis",
      matchIfMissing = true)
  RedisCacheConfiguration redisCacheConfiguration(CacheProperties cacheProperties, JsonMapper jsonMapper) {
    return redisCacheDefaults(cacheProperties, jsonMapper);
  }

  @Bean
  @ConditionalOnProperty(
      name = "spring.cache.type",
      havingValue = "redis",
      matchIfMissing = true)
  RedisCacheManagerBuilderCustomizer transactionAwareRedisCacheManagerCustomizer() {
    return builder -> builder.transactionAware();
  }

  private static RedisCacheConfiguration redisCacheDefaults(CacheProperties cacheProperties, JsonMapper jsonMapper) {
    RedisCacheConfiguration config = RedisCacheConfiguration.defaultCacheConfig();
    CacheProperties.Redis redis = cacheProperties.getRedis();
    if (redis.getTimeToLive() != null) {
      config = config.entryTtl(redis.getTimeToLive());
    }
    if (!redis.isCacheNullValues()) {
      config = config.disableCachingNullValues();
    }
    if (redis.getKeyPrefix() != null) {
      config = config.prefixCacheNameWith(redis.getKeyPrefix());
    }
    if (!redis.isUseKeyPrefix()) {
      config = config.disableKeyPrefix();
    }
    return config.serializeValuesWith(
        SerializationPair.fromSerializer(
            new JacksonJsonRedisSerializer<>(jsonMapper, ProjectContextResponse.class)));
  }

  @Bean
  CachingConfigurer cachingConfigurer(ProjectContextCacheInvalidator invalidator) {
    return new CachingConfigurer() {
      @Override
      public CacheErrorHandler errorHandler() {
        return new ProjectContextCacheErrorHandler(invalidator);
      }
    };
  }
}