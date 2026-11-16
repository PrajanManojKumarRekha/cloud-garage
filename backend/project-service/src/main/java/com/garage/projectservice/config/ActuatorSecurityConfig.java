package com.garage.projectservice.config;

import jakarta.servlet.http.HttpServletRequest;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.springframework.boot.autoconfigure.condition.ConditionalOnWebApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.util.matcher.RequestMatcher;

/**
 * Exposes health probes publicly while keeping metrics off the public internet. Metrics and
 * Prometheus are allowed only when {@code garage.management.expose-metrics=true} (dev-local and
 * internal cloud-dev CAE scrape) or when callers use a valid {@code X-Internal-Secret}.
 */
@Configuration
@EnableWebSecurity
@EnableConfigurationProperties({ActuatorExposureProperties.class, InternalAccessProperties.class})
@ConditionalOnWebApplication
public class ActuatorSecurityConfig {

  private final ActuatorExposureProperties exposureProperties;
  private final InternalAccessProperties internalAccessProperties;

  public ActuatorSecurityConfig(
      ActuatorExposureProperties exposureProperties,
      InternalAccessProperties internalAccessProperties) {
    this.exposureProperties = exposureProperties;
    this.internalAccessProperties = internalAccessProperties;
  }

  @Bean
  @Order(1)
  SecurityFilterChain actuatorSecurityFilterChain(HttpSecurity http) throws Exception {
    http.securityMatcher("/actuator/**")
        .authorizeHttpRequests(
            requests -> {
              requests
                  .requestMatchers("/actuator/health", "/actuator/health/**")
                  .permitAll();
              if (exposureProperties.exposeMetrics()) {
                requests
                    .requestMatchers(
                        "/actuator/metrics",
                        "/actuator/metrics/**",
                        "/actuator/prometheus")
                    .permitAll();
              }
              requests
                  .requestMatchers(new InternalPrometheusRequestMatcher(internalAccessProperties))
                  .permitAll();
              requests.anyRequest().denyAll();
            })
        .csrf(csrf -> csrf.disable());
    return http.build();
  }

  @Bean
  @Order(2)
  SecurityFilterChain applicationSecurityFilterChain(HttpSecurity http) throws Exception {
    http.authorizeHttpRequests(requests -> requests.anyRequest().permitAll())
        .csrf(csrf -> csrf.disable());
    return http.build();
  }

  /** Permits in-environment scrapers that present the shared internal API secret. */
  static final class InternalPrometheusRequestMatcher implements RequestMatcher {

    private final byte[] expectedSecret;

    InternalPrometheusRequestMatcher(InternalAccessProperties properties) {
      String secret = properties.secret();
      this.expectedSecret =
          secret == null || secret.isBlank() ? null : secret.getBytes(StandardCharsets.UTF_8);
    }

    @Override
    public boolean matches(HttpServletRequest request) {
      if (expectedSecret == null) {
        return false;
      }
      String path = request.getRequestURI();
      if (!path.equals("/actuator/prometheus") && !path.startsWith("/actuator/metrics")) {
        return false;
      }
      String provided = request.getHeader(InternalAccessInterceptor.HEADER);
      if (provided == null) {
        return false;
      }
      return MessageDigest.isEqual(
          expectedSecret, provided.getBytes(StandardCharsets.UTF_8));
    }
  }
}