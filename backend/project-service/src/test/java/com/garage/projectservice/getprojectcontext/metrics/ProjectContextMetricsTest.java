package com.garage.projectservice.getprojectcontext.metrics;

import static org.assertj.core.api.Assertions.assertThat;

import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class ProjectContextMetricsTest {

  private SimpleMeterRegistry registry;
  private ProjectContextMetrics metrics;

  @BeforeEach
  void setUp() {
    registry = new SimpleMeterRegistry();
    metrics = new ProjectContextMetrics(registry);
  }

  @Test
  void registersAllTimers() {
    assertThat(registry.find(ProjectContextMetrics.GET_TOTAL).timer()).isNotNull();
    assertThat(registry.find(ProjectContextMetrics.REPO_PROJECT).timer()).isNotNull();
    assertThat(registry.find(ProjectContextMetrics.REPO_COMPONENTS).timer()).isNotNull();
    assertThat(registry.find(ProjectContextMetrics.REPO_RELATIONSHIPS).timer()).isNotNull();
    assertThat(registry.find(ProjectContextMetrics.REPO_ENVIRONMENTS).timer()).isNotNull();
    assertThat(registry.find(ProjectContextMetrics.REPO_DATABASE_TABLES).timer()).isNotNull();
  }

  @Test
  void recordGetIncrementsTotalTimer() {
    metrics.recordGet(
        () -> {
          try {
            TimeUnit.MILLISECONDS.sleep(1);
          } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
          }
          return "ok";
        });

    assertThat(registry.get(ProjectContextMetrics.GET_TOTAL).timer().count()).isEqualTo(1);
    assertThat(
            registry.get(ProjectContextMetrics.GET_TOTAL).timer().totalTime(TimeUnit.MILLISECONDS))
        .isGreaterThan(0);
  }

  @Test
  void recordRepositoryTimersIncrementIndependently() {
    metrics.recordProjectLookup(() -> "project");
    metrics.recordComponents(() -> java.util.List.of());
    metrics.recordRelationships(() -> java.util.List.of());
    metrics.recordEnvironments(() -> java.util.List.of());
    metrics.recordDatabaseTables(() -> java.util.List.of());

    assertThat(registry.get(ProjectContextMetrics.REPO_PROJECT).timer().count()).isEqualTo(1);
    assertThat(registry.get(ProjectContextMetrics.REPO_COMPONENTS).timer().count()).isEqualTo(1);
    assertThat(registry.get(ProjectContextMetrics.REPO_RELATIONSHIPS).timer().count()).isEqualTo(1);
    assertThat(registry.get(ProjectContextMetrics.REPO_ENVIRONMENTS).timer().count()).isEqualTo(1);
    assertThat(registry.get(ProjectContextMetrics.REPO_DATABASE_TABLES).timer().count())
        .isEqualTo(1);
  }
}
