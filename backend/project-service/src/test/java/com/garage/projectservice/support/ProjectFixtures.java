package com.garage.projectservice.support;

import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import java.util.UUID;
import org.springframework.test.util.ReflectionTestUtils;

public final class ProjectFixtures {

  public static Project project(UUID projectId) {
    Project project =
        new Project(
            UUID.fromString("11111111-1111-1111-1111-111111111111"),
            "Cloud Garage",
            "Project description",
            ArchitectureType.MONOLITH);
    if (projectId != null) {
      ReflectionTestUtils.setField(project, "projectId", projectId);
    }
    return project;
  }

  private ProjectFixtures() {}
}
