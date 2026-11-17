package com.garage.apigateway.metrics;

import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import java.util.concurrent.atomic.AtomicReference;
import org.springframework.stereotype.Component;
import reactor.core.publisher.Mono;
import reactor.core.publisher.SignalType;

/**
 * Micrometer timers for the project-service downstream HTTP exchange from the gateway route.
 *
 * <p>Spring Cloud Gateway's built-in {@code spring.cloud.gateway.requests} timer spans the full
 * route filter chain (including JWT validation, identity resolution, and rate limiting). This
 * timer starts after those filters and measures Retry plus Netty HTTP forwarding to Project
 * Service, including backoff between retry attempts.
 */
@Component
public class GatewayProjectProxyMetrics {

  public static final String PROJECT_PROXY = "garage.gateway.project.proxy";

  private static final String OUTCOME_TAG = "outcome";
  private static final String OUTCOME_SUCCESS = "success";
  private static final String OUTCOME_FAILURE = "failure";
  private static final String OUTCOME_CANCELLED = "cancelled";

  private final MeterRegistry registry;
  private final Timer successTimer;
  private final Timer failureTimer;
  private final Timer cancelledTimer;

  public GatewayProjectProxyMetrics(MeterRegistry registry) {
    this.registry = registry;
    this.successTimer =
        Timer.builder(PROJECT_PROXY)
            .description("Project Service downstream HTTP proxy latency (retry-aware)")
            .tag(OUTCOME_TAG, OUTCOME_SUCCESS)
            .register(registry);
    this.failureTimer =
        Timer.builder(PROJECT_PROXY)
            .description("Project Service downstream HTTP proxy latency (retry-aware)")
            .tag(OUTCOME_TAG, OUTCOME_FAILURE)
            .register(registry);
    this.cancelledTimer =
        Timer.builder(PROJECT_PROXY)
            .description("Project Service downstream HTTP proxy latency (retry-aware)")
            .tag(OUTCOME_TAG, OUTCOME_CANCELLED)
            .register(registry);
  }

  /**
   * Starts timing when the returned {@link Mono} is subscribed; records duration on complete,
   * error, or cancel.
   */
  public Mono<Void> recordProjectProxy(Mono<Void> downstream) {
    return Mono.defer(
        () -> {
          AtomicReference<Timer.Sample> sampleRef = new AtomicReference<>();
          return downstream
              .doOnSubscribe(ignored -> sampleRef.set(Timer.start(registry)))
              .doFinally(
                  signalType -> {
                    Timer.Sample sample = sampleRef.get();
                    if (sample == null) {
                      return;
                    }
                    switch (signalType) {
                      case ON_COMPLETE -> sample.stop(successTimer);
                      case ON_ERROR -> sample.stop(failureTimer);
                      case CANCEL -> sample.stop(cancelledTimer);
                      default -> sample.stop(failureTimer);
                    }
                  });
        });
  }
}