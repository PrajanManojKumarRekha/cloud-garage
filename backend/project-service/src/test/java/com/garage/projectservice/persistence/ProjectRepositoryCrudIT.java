package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;
import org.springframework.jdbc.core.JdbcTemplate;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class ProjectRepositoryCrudIT extends PostgresTestContainer {

  @Autowired private TestEntityManager entityManager;

  @Autowired private ProjectRepositoryCrudRepository repository;

  @Autowired private JdbcTemplate jdbcTemplate;

  @Test
  void returnsRepositoriesForRequestedProjectOnly() {
    Project project = persistProject("Requested");
    Project otherProject = persistProject("Other");
    CodeRepository requested = persistRepository(project.getProjectId(), "Requested repository");
    persistRepository(otherProject.getProjectId(), "Other repository");
    entityManager.clear();

    assertThat(repository.findAllByProjectIdOrderByNameAscRepositoryIdAsc(project.getProjectId()))
        .extracting(CodeRepository::getRepositoryId)
        .containsExactly(requested.getRepositoryId());
  }

  @Test
  void ordersRepositoriesByNameAndRepositoryId() {
    Project project = persistProject("Requested");
    persistRepository(project.getProjectId(), "Web");
    persistRepository(project.getProjectId(), "API");
    persistRepository(project.getProjectId(), "API");
    entityManager.flush();
    entityManager.clear();

    List<UUID> actual =
        repository.findAllByProjectIdOrderByNameAscRepositoryIdAsc(project.getProjectId()).stream()
            .map(CodeRepository::getRepositoryId)
            .toList();
    List<UUID> expected =
        jdbcTemplate.queryForList(
            "select repository_id from code_repositories where project_id = ?"
                + " order by name, repository_id",
            UUID.class,
            project.getProjectId());

    assertThat(actual).containsExactlyElementsOf(expected);
  }

  @Test
  void findsRepositoryByProjectAndRepositoryId() {
    Project project = persistProject("Requested");
    CodeRepository repositoryEntity = persistRepository(project.getProjectId(), "API");
    entityManager.clear();

    assertThat(
            repository.findByRepositoryIdAndProjectId(
                repositoryEntity.getRepositoryId(), project.getProjectId()))
        .isPresent()
        .get()
        .extracting(CodeRepository::getName)
        .isEqualTo("API");
  }

  @Test
  void doesNotFindRepositoryWhenProjectDoesNotMatch() {
    Project project = persistProject("Requested");
    Project otherProject = persistProject("Other");
    CodeRepository repositoryEntity = persistRepository(otherProject.getProjectId(), "API");
    entityManager.clear();

    assertThat(
            repository.findByRepositoryIdAndProjectId(
                repositoryEntity.getRepositoryId(), project.getProjectId()))
        .isEmpty();
  }

  private Project persistProject(String name) {
    return entityManager.persistAndFlush(
        new Project(UUID.randomUUID(), name, "Description", ArchitectureType.MONOLITH));
  }

  private CodeRepository persistRepository(UUID projectId, String name) {
    return entityManager.persistAndFlush(
        new CodeRepository(projectId, name, "https://github.com/garage/" + name, "github", "main"));
  }
}
