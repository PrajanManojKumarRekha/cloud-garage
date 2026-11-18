package com.garage.apigateway.metrics;

import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import java.util.concurrent.atomic.AtomicReference;
import org.springframework.stereotype.Component;
import reactor.core.publisher.Mono;
import reactor.core.publisher.SignalType;

/** Micrometer timers for outbound User Service identity resolution in the gateway filter. */
@Component
public class GatewayIdentityMetrics {

  public static final String IDENTITY_RESOLUTION = "garage.gateway.identity.resolution";

  private static final String OUTCOME_TAG = "outcome";
  private static final String OUTCOME_SUCCESS = "success";
  private static final String OUTCOME_FAILURE = "failure";

  private final MeterRegistry registry;
  private final Timer successTimer;
  private final Timer failureTimer;

  public GatewayIdentityMetrics(MeterRegistry registry) {
    this.registry = registry;
    this.successTimer =
        Timer.builder(IDENTITY_RESOLUTION)
            .description("User Service PUT /api/v1/users/me identity resolution latency")
            .tag(OUTCOME_TAG, OUTCOME_SUCCESS)
            .register(registry);
    this.failureTimer =
        Timer.builder(IDENTITY_RESOLUTION)
            .description("User Service PUT /api/v1/users/me identity resolution latency")
            .tag(OUTCOME_TAG, OUTCOME_FAILURE)
            .register(registry);
  }

  /**
   * Starts timing when the returned {@link Mono} is subscribed; records duration on complete,
   * error, or cancel (cancel and error count as failure).
   */
  public <T> Mono<T> recordIdentityResolution(Mono<T> resolution) {
    return Mono.defer(
        () -> {
          AtomicReference<Timer.Sample> sampleRef = new AtomicReference<>();
          return resolution
              .doOnSubscribe(ignored -> sampleRef.set(Timer.start(registry)))
              .doFinally(
                  signalType -> {
                    Timer.Sample sample = sampleRef.get();
                    if (sample == null) {
                      return;
                    }
                    if (signalType == SignalType.ON_COMPLETE) {
                      sample.stop(successTimer);
                    } else {
                      sample.stop(failureTimer);
                    }
                  });
        });
  }
}
