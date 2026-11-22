package com.garage.userservice.identityresolution.cache;

import com.garage.userservice.config.IdentityCacheConfiguration;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.cache.transaction.TransactionAwareCacheDecorator;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/** Evicts identity entries after commit and prevents reuse when an eviction fails. */
@Component
public class IdentityCacheInvalidator {

  private static final Logger log = LoggerFactory.getLogger(IdentityCacheInvalidator.class);

  private final CacheManager cacheManager;
  private final IdentityCacheKeyGenerator keyGenerator;
  private final IdentityCacheCircuitBreaker circuitBreaker;
  private final Set<String> untrustedKeys = ConcurrentHashMap.newKeySet();

  public IdentityCacheInvalidator(
      CacheManager cacheManager,
      IdentityCacheKeyGenerator keyGenerator,
      IdentityCacheCircuitBreaker circuitBreaker) {
    this.cacheManager = cacheManager;
    this.keyGenerator = keyGenerator;
    this.circuitBreaker = circuitBreaker;
  }

  /** Schedules eviction after commit when a transaction is active; otherwise evicts immediately. */
  public void invalidate(AuthenticatedIdentity identity) {
    String key = keyGenerator.generate(identity);
    if (TransactionSynchronizationManager.isSynchronizationActive()) {
      TransactionSynchronizationManager.registerSynchronization(
          new TransactionSynchronization() {
            @Override
            public void afterCommit() {
              evictNow(key);
            }
          });
      return;
    }
    evictNow(key);
  }

  /** Returns false while a previously failed eviction cannot be completed. */
  public boolean isCacheTrusted(AuthenticatedIdentity identity) {
    if (!circuitBreaker.isCallPermitted()) {
      return false;
    }
    String key = keyGenerator.generate(identity);
    return !untrustedKeys.contains(key) || evictNow(key);
  }

  void markUntrusted(Object key) {
    if (key instanceof String text && !text.isBlank()) {
      untrustedKeys.add(text);
    }
  }

  boolean isUntrusted(AuthenticatedIdentity identity) {
    return untrustedKeys.contains(keyGenerator.generate(identity));
  }

  private boolean evictNow(String key) {
    if (!circuitBreaker.isCallPermitted()) {
      untrustedKeys.add(key);
      return false;
    }
    Cache cache = unwrap(cacheManager.getCache(IdentityCacheConfiguration.IDENTITY_CACHE_NAME));
    if (cache == null) {
      untrustedKeys.remove(key);
      return true;
    }
    try {
      cache.evict(key);
      untrustedKeys.remove(key);
      return true;
    } catch (RuntimeException exception) {
      circuitBreaker.recordFailure();
      untrustedKeys.add(key);
      log.error(
          "Failed to invalidate identity cache key={}; PostgreSQL will be used until eviction succeeds",
          key,
          exception);
      return false;
    }
  }

  private static Cache unwrap(Cache cache) {
    if (cache instanceof TransactionAwareCacheDecorator decorator) {
      return decorator.getTargetCache();
    }
    return cache;
  }
}
