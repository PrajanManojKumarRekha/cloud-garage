package com.garage.projectservice.config;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;

class ActuatorSecurityConfigInternalSecretTest {

  @Test
  void matchesPrometheusWhenInternalSecretHeaderMatches() {
    var matcher =
        new ActuatorSecurityConfig.InternalPrometheusRequestMatcher(
            new InternalAccessProperties("shared-secret"));
    var request = new MockHttpServletRequest();
    request.setRequestURI("/actuator/prometheus");
    request.addHeader(InternalAccessInterceptor.HEADER, "shared-secret");

    assertThat(matcher.matches(request)).isTrue();
  }

  @Test
  void rejectsPrometheusWhenSecretMissingOrWrong() {
    var matcher =
        new ActuatorSecurityConfig.InternalPrometheusRequestMatcher(
            new InternalAccessProperties("shared-secret"));
    var request = new MockHttpServletRequest();
    request.setRequestURI("/actuator/prometheus");

    assertThat(matcher.matches(request)).isFalse();

    request.addHeader(InternalAccessInterceptor.HEADER, "wrong");
    assertThat(matcher.matches(request)).isFalse();
  }
}
