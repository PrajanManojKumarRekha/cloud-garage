package com.garage.projectservice.config;

import org.springframework.boot.autoconfigure.condition.ConditionalOnWebApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.web.SecurityFilterChain;

/**
 * Exposes health probes publicly while keeping metrics endpoints off the open network unless
 * {@code garage.management.expose-metrics=true} (dev-local only).
 */
@Configuration
@EnableWebSecurity
@EnableConfigurationProperties(ActuatorExposureProperties.class)
@ConditionalOnWebApplication
public class ActuatorSecurityConfig {

  private final ActuatorExposureProperties exposureProperties;

  public ActuatorSecurityConfig(ActuatorExposureProperties exposureProperties) {
    this.exposureProperties = exposureProperties;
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
}