package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThatNoException;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import org.junit.jupiter.api.Test;
import org.springframework.cache.Cache;

class IdentityCacheErrorHandlerTest {

  private final IdentityCacheInvalidator invalidator = mock(IdentityCacheInvalidator.class);
  private final IdentityCacheCircuitBreaker circuitBreaker =
      mock(IdentityCacheCircuitBreaker.class);
  private final IdentityCacheErrorHandler handler =
      new IdentityCacheErrorHandler(invalidator, circuitBreaker);
  private final Cache cache = cache();
  private final RuntimeException failure = new IllegalStateException("redis unavailable");

  @Test
  void getAndPutFailuresAllowPostgresFallback() {
    assertThatNoException()
        .isThrownBy(() -> handler.handleCacheGetError(failure, cache, "hashed-key"));
    assertThatNoException()
        .isThrownBy(
            () -> handler.handleCachePutError(failure, cache, "hashed-key", "cached-value"));

    verify(circuitBreaker, org.mockito.Mockito.times(2)).recordFailure();
  }

  @Test
  void failedEvictionMarksKeyUntrusted() {
    assertThatNoException()
        .isThrownBy(() -> handler.handleCacheEvictError(failure, cache, "hashed-key"));

    verify(invalidator).markUntrusted("hashed-key");
    verify(circuitBreaker).recordFailure();
  }

  @Test
  void clearFailureIsNotSilentlyIgnored() {
    org.assertj.core.api.Assertions.assertThatThrownBy(
            () -> handler.handleCacheClearError(failure, cache))
        .isSameAs(failure);
  }

  private static Cache cache() {
    Cache cache = mock(Cache.class);
    when(cache.getName()).thenReturn("user-identity");
    return cache;
  }
}
