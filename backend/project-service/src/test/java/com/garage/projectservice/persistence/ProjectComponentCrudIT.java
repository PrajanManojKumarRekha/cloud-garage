package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class ProjectComponentCrudIT extends PostgresTestContainer {

  @Autowired private TestEntityManager entityManager;

  @Autowired private ProjectComponentCrudRepository componentRepository;

  @Test
  void listsOnlyRequestedProjectInDeterministicOrder() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    ProjectComponent zulu = persistComponent(project.getProjectId(), "Zulu");
    ProjectComponent alpha = persistComponent(project.getProjectId(), "Alpha");
    persistComponent(otherProject.getProjectId(), "Other");
    entityManager.clear();

    assertThat(
            componentRepository.findAllByProjectIdOrderByNameAscComponentIdAsc(
                project.getProjectId()))
        .extracting(ProjectComponent::getName)
        .containsExactly("Alpha", "Zulu");
    assertThat(zulu.getProjectId()).isEqualTo(project.getProjectId());
    assertThat(alpha.getProjectId()).isEqualTo(project.getProjectId());
  }

  @Test
  void getsOnlyMatchingProjectAndComponent() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    ProjectComponent requested = persistComponent(project.getProjectId(), "Requested");
    ProjectComponent other = persistComponent(otherProject.getProjectId(), "Other");
    entityManager.clear();

    assertThat(
            componentRepository.findByComponentIdAndProjectId(
                requested.getComponentId(), project.getProjectId()))
        .isPresent()
        .get()
        .extracting(ProjectComponent::getComponentId)
        .isEqualTo(requested.getComponentId());
    assertThat(
            componentRepository.findByComponentIdAndProjectId(
                other.getComponentId(), project.getProjectId()))
        .isEmpty();
  }

  private Project persistProject(UUID ownerId, String name) {
    return entityManager.persistAndFlush(
        new Project(ownerId, name, "Description", ArchitectureType.MONOLITH));
  }

  private ProjectComponent persistComponent(UUID projectId, String name) {
    return entityManager.persistAndFlush(
        new ProjectComponent(projectId, null, name, null, "service", "Java", null));
  }
}
