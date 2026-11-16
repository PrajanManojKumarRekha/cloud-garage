package com.garage.projectservice.config;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MockMvc;

class ActuatorSecurityConfigTest {

  @Nested
  @SpringBootTest(
      classes = {ActuatorSecurityConfig.class, BaseTestConfig.class},
      webEnvironment = SpringBootTest.WebEnvironment.MOCK)
  @AutoConfigureMockMvc
  @TestPropertySource(properties = "garage.management.expose-metrics=false")
  class MetricsDeniedByDefault {

    @Autowired private MockMvc mvc;

    @Test
    void deniesPrometheusEndpoint() throws Exception {
      mvc.perform(get("/actuator/prometheus")).andExpect(status().isForbidden());
    }

    @Test
    void deniesMetricsEndpoint() throws Exception {
      mvc.perform(get("/actuator/metrics")).andExpect(status().isForbidden());
    }
  }

  @Nested
  @SpringBootTest(
      classes = {ActuatorSecurityConfig.class, BaseTestConfig.class},
      webEnvironment = SpringBootTest.WebEnvironment.MOCK)
  @AutoConfigureMockMvc
  @TestPropertySource(properties = "garage.management.expose-metrics=true")
  class MetricsExposedWhenEnabled {

    @Autowired private MockMvc mvc;

    @Test
    void allowsPrometheusPastSecurityFilter() throws Exception {
      mvc.perform(get("/actuator/prometheus"))
          .andExpect(
              result -> assertThat(result.getResponse().getStatus()).isNotEqualTo(403));
    }

    @Test
    void allowsMetricsPastSecurityFilter() throws Exception {
      mvc.perform(get("/actuator/metrics"))
          .andExpect(
              result -> assertThat(result.getResponse().getStatus()).isNotEqualTo(403));
    }
  }

  @Configuration
  @Import(ActuatorSecurityConfig.class)
  @EnableConfigurationProperties({
    ActuatorExposureProperties.class,
    InternalAccessProperties.class
  })
  static class BaseTestConfig {}
}