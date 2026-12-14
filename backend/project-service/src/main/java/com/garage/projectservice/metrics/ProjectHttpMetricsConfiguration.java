package com.garage.projectservice.metrics;

import io.micrometer.core.instrument.MeterRegistry;
import jakarta.servlet.DispatcherType;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;

@Configuration
public class ProjectHttpMetricsConfiguration {

  @Bean
  FilterRegistrationBean<ProjectContextHttpMetricsFilter>
      projectContextHttpMetricsFilterRegistration(
          MeterRegistry registry, ProjectHttpMetrics httpMetrics) {
    FilterRegistrationBean<ProjectContextHttpMetricsFilter> registration =
        new FilterRegistrationBean<>(new ProjectContextHttpMetricsFilter(registry, httpMetrics));
    registration.setOrder(Ordered.HIGHEST_PRECEDENCE);
    registration.setDispatcherTypes(
        DispatcherType.REQUEST, DispatcherType.ASYNC, DispatcherType.ERROR);
    registration.addUrlPatterns("/*");
    return registration;
  }
}
