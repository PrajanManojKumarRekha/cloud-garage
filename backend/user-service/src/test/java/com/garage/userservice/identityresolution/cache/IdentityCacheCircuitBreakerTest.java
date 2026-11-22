package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.util.concurrent.atomic.AtomicLong;
import org.junit.jupiter.api.Test;

class IdentityCacheCircuitBreakerTest {

  @Test
  void opensAfterFailure() {
    var breaker = new IdentityCacheCircuitBreaker(Duration.ofSeconds(30));

    assertThat(breaker.isCallPermitted()).isTrue();
    breaker.recordFailure();
    assertThat(breaker.isCallPermitted()).isFalse();
  }

  @Test
  void permitsRedisAfterCooldown() {
    var nanoTime = new AtomicLong(1_000);
    var breaker = new IdentityCacheCircuitBreaker(Duration.ofSeconds(30), nanoTime::get);

    breaker.recordFailure();
    assertThat(breaker.isCallPermitted()).isFalse();

    nanoTime.addAndGet(Duration.ofSeconds(30).toNanos());

    assertThat(breaker.isCallPermitted()).isTrue();
  }
}
