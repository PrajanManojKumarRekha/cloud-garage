package com.garage.projectservice.metrics;

import static org.assertj.core.api.Assertions.assertThat;

import io.micrometer.core.instrument.Timer;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class ProjectHttpMetricsTest {

  private SimpleMeterRegistry registry;
  private ProjectHttpMetrics metrics;

  @BeforeEach
  void setUp() {
    registry = new SimpleMeterRegistry();
    metrics = new ProjectHttpMetrics(registry);
  }

  @Test
  void recordsDurationWithMethodAndStatusTags() throws InterruptedException {
    Timer.Sample sample = Timer.start(registry);
    Thread.sleep(5);
    metrics.record(sample, "GET", 200);

    assertThat(
            registry
                .find(ProjectHttpMetrics.HTTP_REQUEST)
                .tag("method", "GET")
                .tag("status", "200")
                .timer()
                .count())
        .isEqualTo(1);
    assertThat(
            registry
                .find(ProjectHttpMetrics.HTTP_REQUEST)
                .tag("method", "GET")
                .tag("status", "200")
                .timer()
                .totalTime(TimeUnit.MILLISECONDS))
        .isGreaterThan(0);
  }
}
