package com.garage.projectservice.metrics;

import jakarta.servlet.AsyncEvent;
import jakarta.servlet.AsyncListener;
import jakarta.servlet.Filter;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.ServletRequest;
import jakarta.servlet.ServletResponse;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import java.io.IOException;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.regex.Pattern;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpMethod;
import org.springframework.stereotype.Component;

/**
 * Times {@code GET /api/{version}/projects/{projectId}/context} from the start of the Servlet
 * filter chain through response completion.
 *
 * <p>Placed at {@link Ordered#HIGHEST_PRECEDENCE} so timing includes Spring Security and the full
 * MVC pipeline, matching the boundaries of {@code http.server.requests}. For asynchronous
 * dispatches, recording is deferred until the async context completes.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
@ConditionalOnBean(MeterRegistry.class)
public class ProjectContextHttpMetricsFilter implements Filter {

  private static final Pattern CONTEXT_PATH =
      Pattern.compile("^/api/[^/]+/projects/[0-9a-fA-F-]{36}/context$");

  private final MeterRegistry registry;
  private final ProjectHttpMetrics httpMetrics;

  public ProjectContextHttpMetricsFilter(MeterRegistry registry, ProjectHttpMetrics httpMetrics) {
    this.registry = registry;
    this.httpMetrics = httpMetrics;
  }

  @Override
  public void doFilter(ServletRequest servletRequest, ServletResponse servletResponse, FilterChain chain)
      throws IOException, ServletException {
    if (!(servletRequest instanceof HttpServletRequest request)
        || !(servletResponse instanceof HttpServletResponse response)) {
      chain.doFilter(servletRequest, servletResponse);
      return;
    }
    if (!matchesContextGet(request)) {
      chain.doFilter(servletRequest, servletResponse);
      return;
    }

    Timer.Sample sample = Timer.start(registry);
    AtomicBoolean recorded = new AtomicBoolean(false);
    Runnable recordOnce =
        () -> {
          if (recorded.compareAndSet(false, true)) {
            int status = response.getStatus();
            if (status == 0) {
              status = HttpServletResponse.SC_OK;
            }
            httpMetrics.record(sample, request.getMethod(), status);
          }
        };

    try {
      chain.doFilter(servletRequest, servletResponse);
      if (request.isAsyncStarted()) {
        request
            .getAsyncContext()
            .addListener(
                new AsyncListener() {
                  @Override
                  public void onComplete(AsyncEvent event) {
                    recordOnce.run();
                  }

                  @Override
                  public void onTimeout(AsyncEvent event) {
                    recordOnce.run();
                  }

                  @Override
                  public void onError(AsyncEvent event) {
                    recordOnce.run();
                  }

                  @Override
                  public void onStartAsync(AsyncEvent event) {}
                });
      }
    } finally {
      if (!request.isAsyncStarted()) {
        recordOnce.run();
      }
    }
  }

  private static boolean matchesContextGet(HttpServletRequest request) {
    if (!HttpMethod.GET.matches(request.getMethod())) {
      return false;
    }
    return CONTEXT_PATH.matcher(request.getRequestURI()).matches();
  }
}