package com.garage.projectservice.getprojectcontext.metrics;

import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import java.util.function.Supplier;
import org.springframework.stereotype.Component;

/** Micrometer timers for Get Project Context repository and total latency. */
@Component
public class ProjectContextMetrics {

  public static final String GET_TOTAL = "garage.project.context.get";
  public static final String REPO_PROJECT = "garage.project.context.repo.project";
  public static final String REPO_COMPONENTS = "garage.project.context.repo.components";
  public static final String REPO_RELATIONSHIPS = "garage.project.context.repo.relationships";
  public static final String REPO_ENVIRONMENTS = "garage.project.context.repo.environments";
  public static final String REPO_DATABASE_TABLES = "garage.project.context.repo.database_tables";

  private final Timer getTotal;
  private final Timer repoProject;
  private final Timer repoComponents;
  private final Timer repoRelationships;
  private final Timer repoEnvironments;
  private final Timer repoDatabaseTables;

  public ProjectContextMetrics(MeterRegistry registry) {
    this.getTotal =
        Timer.builder(GET_TOTAL)
            .description("Total time to build Get Project Context response")
            .register(registry);
    this.repoProject =
        Timer.builder(REPO_PROJECT)
            .description("Project ownership lookup for Get Project Context")
            .register(registry);
    this.repoComponents =
        Timer.builder(REPO_COMPONENTS)
            .description("Component list query for Get Project Context")
            .register(registry);
    this.repoRelationships =
        Timer.builder(REPO_RELATIONSHIPS)
            .description("Relationship list query for Get Project Context")
            .register(registry);
    this.repoEnvironments =
        Timer.builder(REPO_ENVIRONMENTS)
            .description("Environment list query for Get Project Context")
            .register(registry);
    this.repoDatabaseTables =
        Timer.builder(REPO_DATABASE_TABLES)
            .description("Database table metadata query for Get Project Context")
            .register(registry);
  }

  public <T> T recordGet(Supplier<T> action) {
    return getTotal.record(action);
  }

  public <T> T recordProjectLookup(Supplier<T> action) {
    return repoProject.record(action);
  }

  public <T> T recordComponents(Supplier<T> action) {
    return repoComponents.record(action);
  }

  public <T> T recordRelationships(Supplier<T> action) {
    return repoRelationships.record(action);
  }

  public <T> T recordEnvironments(Supplier<T> action) {
    return repoEnvironments.record(action);
  }

  public <T> T recordDatabaseTables(Supplier<T> action) {
    return repoDatabaseTables.record(action);
  }
}
