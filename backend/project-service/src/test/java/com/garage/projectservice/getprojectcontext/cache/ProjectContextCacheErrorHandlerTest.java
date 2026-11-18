package com.garage.projectservice.getprojectcontext.cache;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;

import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.cache.Cache;

class ProjectContextCacheErrorHandlerTest {

  @Test
  void evictErrorsMarkTheProjectUntrusted() {
    ProjectContextCacheInvalidator invalidator = mock(ProjectContextCacheInvalidator.class);
    ProjectContextCacheErrorHandler handler = new ProjectContextCacheErrorHandler(invalidator);
    Cache cache = mock(Cache.class);
    UUID projectId = UUID.randomUUID();

    handler.handleCacheEvictError(new IllegalStateException("down"), cache, projectId);

    verify(invalidator).markUntrusted(projectId);
  }
}
