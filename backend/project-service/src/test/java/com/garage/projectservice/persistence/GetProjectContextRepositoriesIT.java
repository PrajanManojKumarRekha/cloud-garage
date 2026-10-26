package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextCodeRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextComponentRepository;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class GetProjectContextRepositoriesIT extends PostgresTestContainer {

  @Autowired private TestEntityManager entityManager;

  @Autowired private GetProjectContextCodeRepository codeRepository;

  @Autowired private GetProjectContextComponentRepository componentRepository;

  @Test
  void returnsRepositoriesForRequestedProjectOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    CodeRepository requested = persistRepository(project.getProjectId(), "Requested repository");
    persistRepository(otherProject.getProjectId(), "Other repository");
    entityManager.clear();

    assertThat(codeRepository.findAllByProjectId(project.getProjectId()))
        .extracting(CodeRepository::getRepositoryId)
        .containsExactly(requested.getRepositoryId());
  }

  @Test
  void returnsComponentsForRequestedProjectOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project = persistProject(ownerId, "Requested");
    Project otherProject = persistProject(ownerId, "Other");
    ProjectComponent requested = persistComponent(project.getProjectId(), "Requested component");
    persistComponent(otherProject.getProjectId(), "Other component");
    entityManager.clear();

    assertThat(componentRepository.findAllByProjectId(project.getProjectId()))
        .extracting(ProjectComponent::getComponentId)
        .containsExactly(requested.getComponentId());
  }

  private Project persistProject(UUID ownerId, String name) {
    return entityManager.persistAndFlush(
        new Project(ownerId, name, "Description", ArchitectureType.MONOLITH));
  }

  private CodeRepository persistRepository(UUID projectId, String name) {
    return entityManager.persistAndFlush(
        new CodeRepository(projectId, name, "https://github.com/garage", "github", "main"));
  }

  private ProjectComponent persistComponent(UUID projectId, String name) {
    return entityManager.persistAndFlush(
        new ProjectComponent(
            projectId, null, name, "Description", "service", "Java", "services/api"));
  }
}
