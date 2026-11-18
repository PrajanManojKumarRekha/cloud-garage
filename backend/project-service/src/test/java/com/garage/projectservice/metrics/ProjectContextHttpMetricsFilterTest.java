package com.garage.projectservice.metrics;

import static org.assertj.core.api.Assertions.assertThat;

import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import jakarta.servlet.FilterChain;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

class ProjectContextHttpMetricsFilterTest {

  private static final UUID PROJECT_ID = UUID.fromString("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee");

  private SimpleMeterRegistry registry;
  private ProjectContextHttpMetricsFilter filter;

  @BeforeEach
  void setUp() {
    registry = new SimpleMeterRegistry();
    ProjectHttpMetrics httpMetrics = new ProjectHttpMetrics(registry);
    filter = new ProjectContextHttpMetricsFilter(registry, httpMetrics);
  }

  @Test
  void recordsTimerForGetProjectContextApiV1Path() throws Exception {
    MockHttpServletRequest request =
        new MockHttpServletRequest("GET", "/api/v1/projects/" + PROJECT_ID + "/context");
    MockHttpServletResponse response = new MockHttpServletResponse();
    FilterChain chain = (req, res) -> ((MockHttpServletResponse) res).setStatus(200);

    filter.doFilter(request, response, chain);

    assertThat(
            registry
                .find(ProjectHttpMetrics.HTTP_REQUEST)
                .tag("method", "GET")
                .tag("status", "200")
                .timer()
                .count())
        .isEqualTo(1);
  }

  @Test
  void recordsTimerForGetProjectContext() throws Exception {
    MockHttpServletRequest request =
        new MockHttpServletRequest("GET", "/api/1/projects/" + PROJECT_ID + "/context");
    MockHttpServletResponse response = new MockHttpServletResponse();
    FilterChain chain = (req, res) -> ((MockHttpServletResponse) res).setStatus(200);

    filter.doFilter(request, response, chain);

    assertThat(
            registry
                .find(ProjectHttpMetrics.HTTP_REQUEST)
                .tag("method", "GET")
                .tag("status", "200")
                .timer()
                .count())
        .isEqualTo(1);
  }

  @Test
  void skipsNonContextPaths() throws Exception {
    MockHttpServletRequest request =
        new MockHttpServletRequest("GET", "/api/1/projects/" + PROJECT_ID);
    MockHttpServletResponse response = new MockHttpServletResponse();

    filter.doFilter(
        request,
        response,
        (req, res) -> {
          // Chain continues with no extra work.
        });

    assertThat(registry.find(ProjectHttpMetrics.HTTP_REQUEST).timers()).isEmpty();
  }

  @Test
  void matchesPathAfterContextPathStripped() {
    MockHttpServletRequest request =
        new MockHttpServletRequest("GET", "/app/api/v1/projects/" + PROJECT_ID + "/context");
    request.setContextPath("/app");
    assertThat(ProjectContextHttpMetricsFilter.matchesContextGet(request)).isTrue();
  }

  @Test
  void skipsNonGetMethods() throws Exception {
    MockHttpServletRequest request =
        new MockHttpServletRequest("POST", "/api/1/projects/" + PROJECT_ID + "/context");
    MockHttpServletResponse response = new MockHttpServletResponse();

    filter.doFilter(
        request,
        response,
        (req, res) -> {
          // Chain continues with no extra work.
        });

    assertThat(registry.find(ProjectHttpMetrics.HTTP_REQUEST).timers()).isEmpty();
  }
}
