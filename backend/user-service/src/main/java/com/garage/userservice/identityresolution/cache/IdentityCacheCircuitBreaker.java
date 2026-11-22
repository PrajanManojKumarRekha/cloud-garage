package com.garage.userservice.identityresolution.cache;

import java.time.Duration;
import java.util.concurrent.atomic.AtomicLong;
import java.util.function.LongSupplier;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/**
 * Temporarily bypasses Redis after a failure so requests can fall back to PostgreSQL immediately.
 */
@Component
public class IdentityCacheCircuitBreaker {

  private final long openDurationNanos;
  private final LongSupplier nanoTime;
  private final AtomicLong openUntilNanos = new AtomicLong(Long.MIN_VALUE);

  @Autowired
  public IdentityCacheCircuitBreaker(
      @Value("${garage.identity-cache.circuit-breaker-open-duration:30s}") Duration openDuration) {
    this(openDuration, System::nanoTime);
  }

  IdentityCacheCircuitBreaker(Duration openDuration, LongSupplier nanoTime) {
    if (openDuration.isNegative() || openDuration.isZero()) {
      throw new IllegalArgumentException("Circuit-breaker open duration must be positive");
    }
    this.openDurationNanos = openDuration.toNanos();
    this.nanoTime = nanoTime;
  }

  /** Returns false while the breaker is open. Once the cooldown expires, Redis is tried again. */
  public boolean isCallPermitted() {
    return nanoTime.getAsLong() >= openUntilNanos.get();
  }

  /** Opens the breaker. A later failure extends the cooldown from that failure. */
  public void recordFailure() {
    openUntilNanos.set(saturatedAdd(nanoTime.getAsLong(), openDurationNanos));
  }

  private static long saturatedAdd(long left, long right) {
    long result = left + right;
    return result < left ? Long.MAX_VALUE : result;
  }
}
