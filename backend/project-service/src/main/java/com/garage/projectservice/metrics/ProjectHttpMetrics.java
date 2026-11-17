package com.garage.projectservice.metrics;

import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import org.springframework.stereotype.Component;

/**
 * Micrometer timer for complete HTTP handling of Get Project Context.
 *
 * <p>Spring Boot's built-in {@code http.server.requests} observation spans the same Servlet
 * lifecycle (filters, security, dispatcher, serialization) when metrics are enabled. In
 * {@code dev-cloud} {@code management.metrics.enable.all} is {@code false}, so that meter is not
 * exported; this timer is scoped to {@code GET .../projects/{id}/context} with low-cardinality tags
 * only.
 */
@Component
public class ProjectHttpMetrics {

  public static final String HTTP_REQUEST = "garage.project.http";

  private static final String METHOD_TAG = "method";
  private static final String STATUS_TAG = "status";

  private final MeterRegistry registry;

  public ProjectHttpMetrics(MeterRegistry registry) {
    this.registry = registry;
  }

  public void record(Timer.Sample sample, String method, int status) {
    sample.stop(
        registry.timer(
            HTTP_REQUEST, METHOD_TAG, method, STATUS_TAG, Integer.toString(status)));
  }
}