package com.garage.projectservice.domain.model;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class ProjectTest {

  @Test
  void marksProjectAsDeleted() {
    Project project =
        new Project(UUID.randomUUID(), "Garage", "Description", ArchitectureType.MONOLITH);
    Instant before = Instant.now();

    project.markDeleted();

    assertThat(project.getDeletedAt()).isBetween(before, Instant.now());
  }

  @Test
  void updatesMutableProjectFields() {
    Project project =
        new Project(UUID.randomUUID(), "Before", "Old description", ArchitectureType.MONOLITH);

    project.update("After", "New description", ArchitectureType.SERVERLESS);

    assertThat(project.getName()).isEqualTo("After");
    assertThat(project.getDescription()).isEqualTo("New description");
    assertThat(project.getArchitectureType()).isEqualTo(ArchitectureType.SERVERLESS);
  }
}
