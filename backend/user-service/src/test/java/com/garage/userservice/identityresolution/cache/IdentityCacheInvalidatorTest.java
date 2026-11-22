package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.userservice.config.IdentityCacheConfiguration;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

class IdentityCacheInvalidatorTest {

  private static final AuthenticatedIdentity IDENTITY =
      new AuthenticatedIdentity("https://issuer.example/", "auth0|alice");
  private static final String KEY = "hashed-key";

  private final CacheManager cacheManager = mock(CacheManager.class);
  private final Cache cache = mock(Cache.class);
  private final IdentityCacheKeyGenerator keyGenerator = mock(IdentityCacheKeyGenerator.class);
  private final IdentityCacheCircuitBreaker circuitBreaker =
      mock(IdentityCacheCircuitBreaker.class);
  private IdentityCacheInvalidator invalidator;

  @BeforeEach
  void setUp() {
    when(cacheManager.getCache(IdentityCacheConfiguration.IDENTITY_CACHE_NAME)).thenReturn(cache);
    when(keyGenerator.generate(IDENTITY)).thenReturn(KEY);
    when(circuitBreaker.isCallPermitted()).thenReturn(true);
    invalidator = new IdentityCacheInvalidator(cacheManager, keyGenerator, circuitBreaker);
  }

  @AfterEach
  void clearTransactionSynchronization() {
    if (TransactionSynchronizationManager.isSynchronizationActive()) {
      TransactionSynchronizationManager.clearSynchronization();
    }
  }

  @Test
  void evictsImmediatelyWithoutTransaction() {
    invalidator.invalidate(IDENTITY);

    verify(cache).evict(KEY);
    assertThat(invalidator.isUntrusted(IDENTITY)).isFalse();
  }

  @Test
  void evictsOnlyAfterTransactionCommits() {
    TransactionSynchronizationManager.initSynchronization();

    invalidator.invalidate(IDENTITY);
    verify(cache, never()).evict(KEY);

    TransactionSynchronizationManager.getSynchronizations().stream()
        .forEach(TransactionSynchronization::afterCommit);

    verify(cache).evict(KEY);
  }

  @Test
  void doesNotEvictWhenTransactionDoesNotCommit() {
    TransactionSynchronizationManager.initSynchronization();

    invalidator.invalidate(IDENTITY);

    verify(cache, never()).evict(KEY);
  }

  @Test
  void failedEvictionDisablesCacheUntilRetrySucceeds() {
    doThrow(new IllegalStateException("redis unavailable")).doNothing().when(cache).evict(KEY);

    invalidator.invalidate(IDENTITY);
    assertThat(invalidator.isUntrusted(IDENTITY)).isTrue();

    assertThat(invalidator.isCacheTrusted(IDENTITY)).isTrue();
    assertThat(invalidator.isUntrusted(IDENTITY)).isFalse();
    verify(cache, org.mockito.Mockito.times(2)).evict(KEY);
  }

  @Test
  void openCircuitSkipsRedisForReadsAndEvictions() {
    when(circuitBreaker.isCallPermitted()).thenReturn(false);

    invalidator.invalidate(IDENTITY);

    assertThat(invalidator.isCacheTrusted(IDENTITY)).isFalse();
    verify(cache, never()).evict(KEY);
  }
}
