package com.garage.userservice.config;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.identityresolution.cache.IdentityCacheCircuitBreaker;
import com.garage.userservice.identityresolution.cache.IdentityCacheErrorHandler;
import com.garage.userservice.identityresolution.cache.IdentityCacheInvalidator;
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

/** Configures the Redis-backed cache used for external-to-internal identity resolution. */
@Configuration(proxyBeanMethods = false)
@EnableCaching(order = Ordered.LOWEST_PRECEDENCE - 1)
@EnableConfigurationProperties(CacheProperties.class)
public class IdentityCacheConfiguration {

  public static final String IDENTITY_CACHE_NAME = "user-identity";

  @Bean
  @ConditionalOnProperty(name = "spring.cache.type", havingValue = "redis", matchIfMissing = true)
  RedisCacheConfiguration redisCacheConfiguration(
      CacheProperties cacheProperties, JsonMapper jsonMapper) {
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
            new JacksonJsonRedisSerializer<>(jsonMapper, UserResponse.class)));
  }

  @Bean
  @ConditionalOnProperty(name = "spring.cache.type", havingValue = "redis", matchIfMissing = true)
  RedisCacheManagerBuilderCustomizer transactionAwareRedisCacheManagerCustomizer() {
    return builder -> builder.transactionAware();
  }

  @Bean
  CachingConfigurer cachingConfigurer(
      IdentityCacheInvalidator invalidator, IdentityCacheCircuitBreaker circuitBreaker) {
    return new CachingConfigurer() {
      @Override
      public CacheErrorHandler errorHandler() {
        return new IdentityCacheErrorHandler(invalidator, circuitBreaker);
      }
    };
  }
}
