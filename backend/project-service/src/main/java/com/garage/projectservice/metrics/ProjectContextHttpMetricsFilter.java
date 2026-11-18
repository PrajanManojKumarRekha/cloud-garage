package com.garage.projectservice.metrics;

import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import jakarta.servlet.AsyncEvent;
import jakarta.servlet.AsyncListener;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.regex.Pattern;
import org.springframework.http.HttpMethod;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * Times {@code GET /api/{version}/projects/{projectId}/context} from the start of the Servlet
 * filter chain through response completion.
 *
 * <p>Registered explicitly via {@link ProjectHttpMetricsConfiguration} so it participates in the
 * servlet container chain before Spring Security (same boundary as {@code http.server.requests}).
 */
public class ProjectContextHttpMetricsFilter extends OncePerRequestFilter {

  private static final Pattern CONTEXT_PATH =
      Pattern.compile("^/api/[^/]+/projects/[0-9a-fA-F-]{36}/context$");

  private final MeterRegistry registry;
  private final ProjectHttpMetrics httpMetrics;

  public ProjectContextHttpMetricsFilter(MeterRegistry registry, ProjectHttpMetrics httpMetrics) {
    this.registry = registry;
    this.httpMetrics = httpMetrics;
  }

  @Override
  protected void doFilterInternal(
      HttpServletRequest request, HttpServletResponse response, FilterChain chain)
      throws ServletException, IOException {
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
      chain.doFilter(request, response);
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

  @Override
  protected boolean shouldNotFilter(HttpServletRequest request) {
    return !matchesContextGet(request);
  }

  static boolean matchesContextGet(HttpServletRequest request) {
    if (!HttpMethod.GET.matches(request.getMethod())) {
      return false;
    }
    return CONTEXT_PATH.matcher(requestPath(request)).matches();
  }

  static String requestPath(HttpServletRequest request) {
    String uri = request.getRequestURI();
    String contextPath = request.getContextPath();
    if (contextPath != null && !contextPath.isEmpty() && uri.startsWith(contextPath)) {
      return uri.substring(contextPath.length());
    }
    return uri;
  }
}
