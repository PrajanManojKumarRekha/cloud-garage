package com.garage.apigateway.metrics;

import static org.assertj.core.api.Assertions.assertThat;

import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import java.time.Duration;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import reactor.core.publisher.Mono;
import reactor.test.StepVerifier;

class GatewayIdentityMetricsTest {

  private SimpleMeterRegistry registry;
  private GatewayIdentityMetrics metrics;

  @BeforeEach
  void setUp() {
    registry = new SimpleMeterRegistry();
    metrics = new GatewayIdentityMetrics(registry);
  }

  @Test
  void recordsSuccessWhenMonoCompletes() {
    StepVerifier.create(
            metrics.recordIdentityResolution(Mono.just("ok")).delayElement(Duration.ofMillis(5)))
        .expectNext("ok")
        .verifyComplete();

    assertThat(registry.get(GatewayIdentityMetrics.IDENTITY_RESOLUTION).timer().count())
        .isEqualTo(1);
    assertThat(
            registry
                .find(GatewayIdentityMetrics.IDENTITY_RESOLUTION)
                .tag("outcome", "success")
                .timer()
                .count())
        .isEqualTo(1);
    assertThat(
            registry
                .find(GatewayIdentityMetrics.IDENTITY_RESOLUTION)
                .tag("outcome", "success")
                .timer()
                .totalTime(TimeUnit.MILLISECONDS))
        .isGreaterThan(0);
  }

  @Test
  void recordsFailureWhenMonoErrors() {
    StepVerifier.create(
            metrics.recordIdentityResolution(Mono.error(new IllegalStateException("boom"))))
        .expectError(IllegalStateException.class)
        .verify();

    assertThat(
            registry
                .find(GatewayIdentityMetrics.IDENTITY_RESOLUTION)
                .tag("outcome", "failure")
                .timer()
                .count())
        .isEqualTo(1);
  }

  @Test
  void doesNotRecordDurationBeforeSubscribe() {
    metrics.recordIdentityResolution(Mono.just("pending"));
    assertThat(
            registry
                .find(GatewayIdentityMetrics.IDENTITY_RESOLUTION)
                .tag("outcome", "success")
                .timer()
                .count())
        .isZero();
    assertThat(
            registry
                .find(GatewayIdentityMetrics.IDENTITY_RESOLUTION)
                .tag("outcome", "failure")
                .timer()
                .count())
        .isZero();
  }
}
