package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;
import org.springframework.dao.DataIntegrityViolationException;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
class ComponentRelationshipCrudIT extends PostgresTestContainer {

  @Autowired private TestEntityManager entityManager;

  @Autowired private ComponentRelationshipCrudRepository relationshipRepository;

  @Test
  void allowsDifferentTypesBetweenTheSameComponents() {
    Project project = persistProject();
    UUID source = persistComponent(project, "Orders").getComponentId();
    UUID target = persistComponent(project, "Orders DB").getComponentId();

    relationshipRepository.saveAndFlush(
        new ComponentRelationship(project.getProjectId(), source, target, "READS_FROM"));
    relationshipRepository.saveAndFlush(
        new ComponentRelationship(project.getProjectId(), source, target, "WRITES_TO"));

    assertThat(relationshipRepository.findAllByProjectId(project.getProjectId()))
        .extracting(ComponentRelationship::getRelationshipType)
        .containsExactlyInAnyOrder("READS_FROM", "WRITES_TO");
  }

  @Test
  void databaseRejectsExactDuplicateRelationship() {
    Project project = persistProject();
    UUID source = persistComponent(project, "Orders").getComponentId();
    UUID target = persistComponent(project, "Payments").getComponentId();
    relationshipRepository.saveAndFlush(
        new ComponentRelationship(project.getProjectId(), source, target, "CALLS"));

    assertThat(
            relationshipRepository
                .existsByProjectIdAndSourceComponentIdAndTargetComponentIdAndRelationshipType(
                    project.getProjectId(), source, target, "CALLS"))
        .isTrue();
    assertThatThrownBy(
            () ->
                relationshipRepository.saveAndFlush(
                    new ComponentRelationship(project.getProjectId(), source, target, "CALLS")))
        .isInstanceOf(DataIntegrityViolationException.class);
  }

  @Test
  void databaseRejectsLegacyRelationshipTypes() {
    Project project = persistProject();
    UUID source = persistComponent(project, "Orders").getComponentId();
    UUID target = persistComponent(project, "Payments").getComponentId();

    assertThatThrownBy(
            () ->
                relationshipRepository.saveAndFlush(
                    new ComponentRelationship(project.getProjectId(), source, target, "http")))
        .isInstanceOf(DataIntegrityViolationException.class);
  }

  @Test
  void findsRelationshipOnlyWithinItsProject() {
    Project project = persistProject();
    Project otherProject = persistProject();
    ComponentRelationship relationship =
        relationshipRepository.saveAndFlush(
            new ComponentRelationship(
                project.getProjectId(),
                persistComponent(project, "Orders").getComponentId(),
                persistComponent(project, "Payments").getComponentId(),
                "CALLS"));
    entityManager.clear();

    assertThat(
            relationshipRepository.findByRelationshipIdAndProjectId(
                relationship.getRelationshipId(), project.getProjectId()))
        .isPresent();
    assertThat(
            relationshipRepository.findByRelationshipIdAndProjectId(
                relationship.getRelationshipId(), otherProject.getProjectId()))
        .isEmpty();
  }

  @Test
  void deletesOnlyRelationshipsTouchingTheComponent() {
    Project project = persistProject();
    UUID orders = persistComponent(project, "Orders").getComponentId();
    UUID payments = persistComponent(project, "Payments").getComponentId();
    UUID gateway = persistComponent(project, "Gateway").getComponentId();
    UUID ledger = persistComponent(project, "Ledger").getComponentId();
    relationshipRepository.saveAndFlush(
        new ComponentRelationship(project.getProjectId(), orders, payments, "CALLS"));
    relationshipRepository.saveAndFlush(
        new ComponentRelationship(project.getProjectId(), gateway, orders, "CALLS"));
    ComponentRelationship unrelated =
        relationshipRepository.saveAndFlush(
            new ComponentRelationship(project.getProjectId(), payments, ledger, "WRITES_TO"));

    int deleted =
        relationshipRepository.deleteAllByProjectIdAndComponentId(project.getProjectId(), orders);
    entityManager.clear();

    assertThat(deleted).isEqualTo(2);
    assertThat(relationshipRepository.findAllByProjectId(project.getProjectId()))
        .extracting(ComponentRelationship::getRelationshipId)
        .containsExactly(unrelated.getRelationshipId());
  }

  private Project persistProject() {
    return entityManager.persistAndFlush(
        new Project(UUID.randomUUID(), "Garage", "Description", ArchitectureType.MICROSERVICES));
  }

  private ProjectComponent persistComponent(Project project, String name) {
    return entityManager.persistAndFlush(
        new ProjectComponent(project.getProjectId(), null, name, null, "service", null, null));
  }
}
