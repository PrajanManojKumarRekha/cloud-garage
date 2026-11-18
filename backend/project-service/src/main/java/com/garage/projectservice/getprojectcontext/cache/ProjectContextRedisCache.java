package com.garage.projectservice.getprojectcontext.cache;

import java.util.concurrent.Callable;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import org.springframework.data.redis.cache.RedisCache;
import org.springframework.data.redis.cache.RedisCacheConfiguration;
import org.springframework.data.redis.cache.RedisCacheWriter;

/**
 * Redis cache whose {@code @Cacheable(sync = true)} path lets concurrent misses for the same key in
 * this JVM share a single load. Misses for different keys never wait on each other, unlike a
 * cache-wide lock.
 *
 * <p>If a key is invalidated while a load is in flight, the loaded value is returned to the caller
 * but not written to Redis, so a concurrent writer cannot be overwritten by a stale populate.
 */
public class ProjectContextRedisCache extends RedisCache {

  private final ConcurrentMap<Object, CompletableFuture<Object>> loadsInFlight =
      new ConcurrentHashMap<>();
  private final ConcurrentMap<Object, Long> invalidatedAtNanos = new ConcurrentHashMap<>();

  protected ProjectContextRedisCache(
      String name, RedisCacheWriter cacheWriter, RedisCacheConfiguration cacheConfiguration) {
    super(name, cacheWriter, cacheConfiguration);
  }

  /** Records that {@code key} was invalidated so in-flight loads skip the subsequent put. */
  public void markInvalidated(Object key) {
    invalidatedAtNanos.put(key, System.nanoTime());
  }

  @Override
  @SuppressWarnings("unchecked")
  public <T> T get(Object key, Callable<T> valueLoader) {
    ValueWrapper cached = get(key);
    if (cached != null) {
      return (T) cached.get();
    }
    return (T) loadOnce(key, valueLoader);
  }

  private Object loadOnce(Object key, Callable<?> valueLoader) {
    CompletableFuture<Object> load = new CompletableFuture<>();
    CompletableFuture<Object> inFlight = loadsInFlight.putIfAbsent(key, load);
    if (inFlight != null) {
      return await(inFlight);
    }
    long loadStartedAt = System.nanoTime();
    try {
      Object value = invokeLoader(key, valueLoader);
      if (value != null && !wasInvalidatedSince(key, loadStartedAt)) {
        put(key, value);
      }
      load.complete(value);
      return value;
    } catch (RuntimeException | Error ex) {
      load.completeExceptionally(ex);
      throw ex;
    } finally {
      loadsInFlight.remove(key, load);
    }
  }

  private boolean wasInvalidatedSince(Object key, long loadStartedAt) {
    Long invalidatedAt = invalidatedAtNanos.get(key);
    return invalidatedAt != null && invalidatedAt >= loadStartedAt;
  }

  private static Object invokeLoader(Object key, Callable<?> valueLoader) {
    try {
      return valueLoader.call();
    } catch (Exception ex) {
      throw new ValueRetrievalException(key, valueLoader, ex);
    }
  }

  private static Object await(CompletableFuture<Object> load) {
    try {
      return load.join();
    } catch (CompletionException ex) {
      if (ex.getCause() instanceof RuntimeException cause) {
        throw cause;
      }
      if (ex.getCause() instanceof Error cause) {
        throw cause;
      }
      throw ex;
    }
  }
}
