package com.garage.projectservice.support;

import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.test.context.TestPropertySource;
import org.testcontainers.containers.GenericContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.utility.DockerImageName;

/** PostgreSQL plus a dedicated Redis, with the project context cache enabled. */
@TestPropertySource(properties = "garage.project-context-cache.enabled=true")
public abstract class RedisCacheTestContainers extends PostgresTestContainer {

  @Container
  @ServiceConnection(name = "redis")
  protected static final GenericContainer<?> REDIS =
      new GenericContainer<>(DockerImageName.parse("redis:7.4-alpine")).withExposedPorts(6379);
}
