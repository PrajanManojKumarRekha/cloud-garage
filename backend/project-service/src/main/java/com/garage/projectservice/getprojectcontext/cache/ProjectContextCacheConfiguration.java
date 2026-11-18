package com.garage.projectservice.getprojectcontext.cache;

import com.garage.projectservice.api.dto.ProjectContextResponse;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBooleanProperty;
import org.springframework.cache.CacheManager;
import org.springframework.cache.annotation.EnableCaching;
import org.springframework.cache.support.NoOpCacheManager;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;
import org.springframework.data.redis.cache.CacheStatisticsCollector;
import org.springframework.data.redis.cache.RedisCacheConfiguration;
import org.springframework.data.redis.cache.RedisCacheWriter;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.serializer.JacksonJsonRedisSerializer;
import org.springframework.data.redis.serializer.RedisSerializationContext.SerializationPair;
import tools.jackson.databind.json.JsonMapper;

/**
 * Redis cache for Get Project Context.
 *
 * <p>Caching advice is ordered ahead of the (lowest-precedence) transaction advice so that, on the
 * same bean, the cache wraps the transaction: lookups happen before a transaction begins, and
 * {@code @CacheEvict} runs after the surrounding method's transaction has committed.
 */
@Configuration(proxyBeanMethods = false)
@EnableCaching(order = Ordered.LOWEST_PRECEDENCE - 1)
public class ProjectContextCacheConfiguration {

  private static final String ENABLED_PROPERTY = "garage.project-context-cache.enabled";

  @Bean
  @ConditionalOnBooleanProperty(name = ENABLED_PROPERTY, matchIfMissing = true)
  CacheManager projectContextCacheManager(
      RedisConnectionFactory connectionFactory,
      JsonMapper jsonMapper,
      ProjectContextCacheProperties properties) {
    RedisCacheConfiguration configuration =
        RedisCacheConfiguration.defaultCacheConfig()
            .entryTtl(properties.ttl())
            .disableCachingNullValues()
            .serializeValuesWith(
                SerializationPair.fromSerializer(
                    new JacksonJsonRedisSerializer<>(jsonMapper, ProjectContextResponse.class)));
    RedisCacheWriter cacheWriter =
        RedisCacheWriter.nonLockingRedisCacheWriter(connectionFactory)
            .withStatisticsCollector(CacheStatisticsCollector.create());
    ProjectContextRedisCacheManager cacheManager =
        new ProjectContextRedisCacheManager(cacheWriter, configuration);
    cacheManager.setTransactionAware(true);
    return cacheManager;
  }

  @Bean
  @ConditionalOnBooleanProperty(name = ENABLED_PROPERTY, havingValue = false)
  CacheManager disabledProjectContextCacheManager() {
    return new NoOpCacheManager();
  }
}
