package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.deleterepository.repository.DeleteProjectRepositoryComponentRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.CodeRepository;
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
class DeleteProjectRepositoryIT extends PostgresTestContainer {

  @Autowired private TestEntityManager entityManager;

  @Autowired private ProjectRepositoryCrudRepository repository;

  @Autowired private DeleteProjectRepositoryComponentRepository componentRepository;

  @Test
  void detectsReferencedRepositoryAndDeletesUnreferencedRepository() {
    Project project =
        entityManager.persistAndFlush(
            new Project(UUID.randomUUID(), "Garage", "Description", ArchitectureType.MONOLITH));
    CodeRepository referenced =
        entityManager.persistAndFlush(
            new CodeRepository(
                project.getProjectId(), "API", "https://github.com/garage/api", "github", "main"));
    CodeRepository unreferenced =
        entityManager.persistAndFlush(
            new CodeRepository(
                project.getProjectId(), "Web", "https://github.com/garage/web", "github", "main"));
    entityManager.persistAndFlush(
        new ProjectComponent(
            project.getProjectId(),
            referenced.getRepositoryId(),
            "API component",
            "Description",
            "service",
            "Java",
            "services/api"));
    entityManager.clear();

    assertThat(componentRepository.existsByRepositoryId(referenced.getRepositoryId())).isTrue();
    assertThat(componentRepository.existsByRepositoryId(unreferenced.getRepositoryId())).isFalse();

    repository.deleteById(unreferenced.getRepositoryId());
    repository.flush();

    assertThat(repository.findById(unreferenced.getRepositoryId())).isEmpty();
    assertThat(repository.findById(referenced.getRepositoryId())).isPresent();
  }
}
