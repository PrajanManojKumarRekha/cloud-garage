package com.garage.apigateway.metrics;

import static org.assertj.core.api.Assertions.assertThat;

import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import java.time.Duration;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import reactor.core.Disposable;
import reactor.core.publisher.Mono;
import reactor.test.StepVerifier;

class GatewayProjectProxyMetricsTest {

  private SimpleMeterRegistry registry;
  private GatewayProjectProxyMetrics metrics;

  @BeforeEach
  void setUp() {
    registry = new SimpleMeterRegistry();
    metrics = new GatewayProjectProxyMetrics(registry);
  }

  @Test
  void recordsSuccessWhenMonoCompletes() {
    StepVerifier.create(
            metrics.recordProjectProxy(Mono.<Void>empty().delayElement(Duration.ofMillis(5))))
        .verifyComplete();

    assertThat(
            registry
                .find(GatewayProjectProxyMetrics.PROJECT_PROXY)
                .tag("outcome", "success")
                .timer()
                .count())
        .isEqualTo(1);
    assertThat(
            registry
                .find(GatewayProjectProxyMetrics.PROJECT_PROXY)
                .tag("outcome", "success")
                .timer()
                .totalTime(TimeUnit.MILLISECONDS))
        .isGreaterThan(0);
  }

  @Test
  void recordsFailureWhenMonoErrors() {
    StepVerifier.create(
            metrics.recordProjectProxy(Mono.error(new IllegalStateException("boom"))))
        .expectError(IllegalStateException.class)
        .verify();

    assertThat(
            registry
                .find(GatewayProjectProxyMetrics.PROJECT_PROXY)
                .tag("outcome", "failure")
                .timer()
                .count())
        .isEqualTo(1);
  }

  @Test
  void recordsCancelledWhenSubscriptionDisposed() {
    Mono<Void> never = metrics.recordProjectProxy(Mono.never());
    Disposable subscription = never.subscribe();
    subscription.dispose();

    assertThat(
            registry
                .find(GatewayProjectProxyMetrics.PROJECT_PROXY)
                .tag("outcome", "cancelled")
                .timer()
                .count())
        .isEqualTo(1);
  }

  @Test
  void doesNotRecordDurationBeforeSubscribe() {
    metrics.recordProjectProxy(Mono.<Void>empty());
    assertThat(
            registry
                .find(GatewayProjectProxyMetrics.PROJECT_PROXY)
                .tag("outcome", "success")
                .timer()
                .count())
        .isZero();
    assertThat(
            registry
                .find(GatewayProjectProxyMetrics.PROJECT_PROXY)
                .tag("outcome", "failure")
                .timer()
                .count())
        .isZero();
    assertThat(
            registry
                .find(GatewayProjectProxyMetrics.PROJECT_PROXY)
                .tag("outcome", "cancelled")
                .timer()
                .count())
        .isZero();
  }
}