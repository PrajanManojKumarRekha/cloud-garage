package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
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
    var breaker = new IdentityCacheCircuitBreaker(Duration.ofNanos(1));

    breaker.recordFailure();

    assertThat(breaker.isCallPermitted()).isTrue();
  }
}
