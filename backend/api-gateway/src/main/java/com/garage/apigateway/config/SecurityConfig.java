package com.garage.apigateway.config;

import static org.springframework.security.config.Customizer.withDefaults;

import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.reactive.EnableWebFluxSecurity;
import org.springframework.security.config.web.server.ServerHttpSecurity;
import org.springframework.security.web.server.SecurityWebFilterChain;
import org.springframework.security.web.server.util.matcher.PathPatternParserServerWebExchangeMatcher;

@Configuration
@EnableWebFluxSecurity
@EnableConfigurationProperties(ActuatorExposureProperties.class)
public class SecurityConfig {

  private final ActuatorExposureProperties exposureProperties;

  public SecurityConfig(ActuatorExposureProperties exposureProperties) {
    this.exposureProperties = exposureProperties;
  }

  @Bean
  @Order(0)
  SecurityWebFilterChain actuatorSecurityWebFilterChain(ServerHttpSecurity http) {
    http.securityMatcher(new PathPatternParserServerWebExchangeMatcher("/actuator/**"))
        .authorizeExchange(
            exchanges -> {
              exchanges
                  .pathMatchers("/actuator/health", "/actuator/health/**")
                  .permitAll();
              if (exposureProperties.exposeMetrics()) {
                exchanges
                    .pathMatchers(
                        "/actuator/metrics", "/actuator/metrics/**", "/actuator/prometheus")
                    .permitAll();
              }
              exchanges.anyExchange().denyAll();
            })
        .csrf(ServerHttpSecurity.CsrfSpec::disable);
    return http.build();
  }

  @Bean
  @Order(1)
  SecurityWebFilterChain securityWebFilterChain(ServerHttpSecurity http) {
    return http.csrf(ServerHttpSecurity.CsrfSpec::disable)
        .authorizeExchange(
            exchanges ->
                exchanges
                    .pathMatchers(HttpMethod.OPTIONS, "/**")
                    .permitAll()
                    .pathMatchers("/actuator/health", "/actuator/health/**")
                    .permitAll()
                    .pathMatchers("/api/**")
                    .authenticated()
                    .anyExchange()
                    .denyAll())
        .oauth2ResourceServer(resourceServer -> resourceServer.jwt(withDefaults()))
        .build();
  }
}
