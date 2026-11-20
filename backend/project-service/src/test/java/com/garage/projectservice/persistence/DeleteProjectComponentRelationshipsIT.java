package com.garage.projectservice.persistence;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.deleteprojectcomponent.service.DeleteProjectComponentService;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.ComponentRelationship;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.persistence.repository.ComponentRelationshipCrudRepository;
import com.garage.projectservice.support.JpaTestCacheSupport;
import com.garage.projectservice.support.PostgresTestContainer;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jpa.test.autoconfigure.TestEntityManager;
import org.springframework.context.annotation.Import;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Import({DeleteProjectComponentService.class, JpaTestCacheSupport.class})
class DeleteProjectComponentRelationshipsIT extends PostgresTestContainer {

  @Autowired private TestEntityManager entityManager;

  @Autowired private DeleteProjectComponentService deleteProjectComponentService;

  @Autowired private ComponentRelationshipCrudRepository relationshipRepository;

  @Autowired private ProjectComponentCrudRepository componentRepository;

  @Test
  void deletingAComponentRemovesItsIncomingAndOutgoingRelationshipsOnly() {
    UUID ownerId = UUID.randomUUID();
    Project project =
        entityManager.persistAndFlush(
            new Project(ownerId, "Garage", "Description", ArchitectureType.MICROSERVICES));
    UUID projectId = project.getProjectId();
    UUID orders = persistComponent(projectId, "Orders");
    UUID payments = persistComponent(projectId, "Payments");
    UUID gateway = persistComponent(projectId, "Gateway");
    persistRelationship(projectId, orders, payments, "CALLS");
    persistRelationship(projectId, gateway, orders, "CALLS");
    ComponentRelationship unrelated = persistRelationship(projectId, gateway, payments, "CALLS");

    deleteProjectComponentService.delete(projectId, orders, ownerId);
    entityManager.flush();
    entityManager.clear();

    assertThat(componentRepository.findById(orders)).isEmpty();
    assertThat(componentRepository.findById(payments)).isPresent();
    assertThat(componentRepository.findById(gateway)).isPresent();
    assertThat(relationshipRepository.findAllByProjectId(projectId))
        .extracting(ComponentRelationship::getRelationshipId)
        .containsExactly(unrelated.getRelationshipId());
  }

  private UUID persistComponent(UUID projectId, String name) {
    return entityManager
        .persistAndFlush(new ProjectComponent(projectId, null, name, null, "service", null, null))
        .getComponentId();
  }

  private ComponentRelationship persistRelationship(
      UUID projectId, UUID source, UUID target, String type) {
    return entityManager.persistAndFlush(
        new ComponentRelationship(projectId, source, target, type));
  }
}
