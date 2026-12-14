package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.listprojects.repository.ListProjectsRepository;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.jdbc.core.JdbcTemplate;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class ProjectRepositoryIT extends PostgresTestContainer {

  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID OTHER_OWNER_ID =
      UUID.fromString("22222222-2222-2222-2222-222222222222");

  @Autowired private TestEntityManager entityManager;

  @Autowired private GetProjectRepository getProjectRepository;

  @Autowired private ListProjectsRepository listProjectsRepository;

  @Autowired private JdbcTemplate jdbcTemplate;

  @Test
  void activeLookupExcludesSoftDeletedProject() {
    Project active = persist("Active", ArchitectureType.MONOLITH);
    Project deleted = persist("Deleted", ArchitectureType.SERVERLESS);
    deleted.markDeleted();
    entityManager.flush();
    entityManager.clear();

    assertThat(
            getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(
                active.getProjectId(), OWNER_ID))
        .isPresent();
    assertThat(
            getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(
                active.getProjectId(), OTHER_OWNER_ID))
        .isEmpty();
    assertThat(
            getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(
                deleted.getProjectId(), OWNER_ID))
        .isEmpty();
    assertThat(getProjectRepository.findById(deleted.getProjectId())).isPresent();
  }

  @Test
  void listExcludesDeletedRowsAndReportsPageMetadata() {
    persist("Alpha", ArchitectureType.MONOLITH);
    persist("Beta", ArchitectureType.HYBRID);
    persist("Other owner", ArchitectureType.SERVERLESS, OTHER_OWNER_ID);
    Project deleted = persist("Deleted", ArchitectureType.UNKNOWN);
    deleted.markDeleted();
    entityManager.flush();
    entityManager.clear();

    var page =
        listProjectsRepository.findAllByOwnerUserIdAndDeletedAtIsNull(
            OWNER_ID, PageRequest.of(0, 1, Sort.by("name")));

    assertThat(page.getContent()).extracting(Project::getName).containsExactly("Alpha");
    assertThat(page.getTotalElements()).isEqualTo(2);
    assertThat(page.getTotalPages()).isEqualTo(2);
  }

  @Test
  void appliesProjectIdTieBreakerForDuplicateSortValues() {
    persist("Same", ArchitectureType.MONOLITH);
    persist("Same", ArchitectureType.SERVERLESS);
    persist("Same", ArchitectureType.HYBRID);
    entityManager.flush();
    entityManager.clear();
    Sort sort = Sort.by("name").and(Sort.by("projectId"));

    List<UUID> actual =
        listProjectsRepository
            .findAllByOwnerUserIdAndDeletedAtIsNull(OWNER_ID, PageRequest.of(0, 10, sort))
            .getContent()
            .stream()
            .map(Project::getProjectId)
            .toList();
    List<UUID> expected =
        jdbcTemplate.queryForList(
            "select project_id from projects where owner_user_id = ? and deleted_at is null"
                + " order by name, project_id",
            UUID.class,
            OWNER_ID);

    assertThat(actual).containsExactlyElementsOf(expected);
  }

  @Test
  void persistsEveryArchitectureTypeUsingEnumNames() {
    for (ArchitectureType architectureType : ArchitectureType.values()) {
      persist(architectureType.name(), architectureType);
    }
    entityManager.flush();
    entityManager.clear();

    List<String> storedValues =
        jdbcTemplate.queryForList(
            "select architecture_type from projects order by architecture_type", String.class);

    assertThat(storedValues)
        .containsExactlyInAnyOrder("MONOLITH", "MICROSERVICES", "SERVERLESS", "HYBRID", "UNKNOWN");
  }

  private Project persist(String name, ArchitectureType architectureType) {
    return persist(name, architectureType, OWNER_ID);
  }

  private Project persist(String name, ArchitectureType architectureType, UUID ownerUserId) {
    Project project = new Project(ownerUserId, name, "Description", architectureType);
    return entityManager.persistAndFlush(project);
  }
}
