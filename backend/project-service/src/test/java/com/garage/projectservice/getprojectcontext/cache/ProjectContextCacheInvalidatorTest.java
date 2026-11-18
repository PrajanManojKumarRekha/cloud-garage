package com.garage.projectservice.getprojectcontext.cache;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.config.CacheConfiguration;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;

class ProjectContextCacheInvalidatorTest {

  private CacheManager cacheManager;
  private Cache cache;
  private ProjectContextCacheInvalidator invalidator;

  @BeforeEach
  void setUp() {
    cacheManager = mock(CacheManager.class);
    cache = mock(Cache.class);
    when(cacheManager.getCache(CacheConfiguration.PROJECT_CONTEXT_CACHE_NAME)).thenReturn(cache);
    invalidator = new ProjectContextCacheInvalidator(cacheManager);
  }

  @Test
  void successfulEvictionClearsUntrustedFlag() {
    UUID projectId = UUID.randomUUID();
    invalidator.markUntrusted(projectId);

    assertThat(invalidator.evictNow(projectId)).isTrue();
    verify(cache).evict(projectId);
    assertThat(invalidator.isUntrusted(projectId)).isFalse();
  }

  @Test
  void failedEvictionMarksProjectUntrusted() {
    UUID projectId = UUID.randomUUID();
    doThrow(new IllegalStateException("redis unavailable")).when(cache).evict(any());

    assertThat(invalidator.evictNow(projectId)).isFalse();
    assertThat(invalidator.isUntrusted(projectId)).isTrue();
    assertThat(invalidator.isCacheTrusted(projectId)).isFalse();
  }
}
