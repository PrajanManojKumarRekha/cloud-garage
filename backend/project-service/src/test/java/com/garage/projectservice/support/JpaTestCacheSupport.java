package com.garage.projectservice.support;

import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.cache.CacheManager;
import org.springframework.cache.support.NoOpCacheManager;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;

/** Minimal cache beans for sliced JPA tests that import write services with cache invalidation. */
@TestConfiguration
@Import(ProjectContextCacheInvalidator.class)
public class JpaTestCacheSupport {

  @Bean
  CacheManager cacheManager() {
    return new NoOpCacheManager();
  }
}
