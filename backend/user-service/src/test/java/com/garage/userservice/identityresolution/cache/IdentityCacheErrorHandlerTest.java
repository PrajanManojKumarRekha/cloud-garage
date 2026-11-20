package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThatNoException;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import org.junit.jupiter.api.Test;
import org.springframework.cache.Cache;

class IdentityCacheErrorHandlerTest {

  private final IdentityCacheErrorHandler handler = new IdentityCacheErrorHandler();
  private final Cache cache = cache();
  private final RuntimeException failure = new IllegalStateException("redis unavailable");

  @Test
  void getAndPutFailuresAllowPostgresFallback() {
    assertThatNoException()
        .isThrownBy(() -> handler.handleCacheGetError(failure, cache, "hashed-key"));
    assertThatNoException()
        .isThrownBy(
            () -> handler.handleCachePutError(failure, cache, "hashed-key", "cached-value"));
  }

  @Test
  void evictionAndClearFailuresAreNotSilentlyIgnored() {
    assertThatThrownBy(() -> handler.handleCacheEvictError(failure, cache, "hashed-key"))
        .isSameAs(failure);
    assertThatThrownBy(() -> handler.handleCacheClearError(failure, cache)).isSameAs(failure);
  }

  private static Cache cache() {
    Cache cache = mock(Cache.class);
    when(cache.getName()).thenReturn("user-identity");
    return cache;
  }
}
