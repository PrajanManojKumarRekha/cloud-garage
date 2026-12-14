package com.garage.projectservice.persistence.repository;

import com.garage.projectservice.domain.model.ComponentRelationship;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface ComponentRelationshipCrudRepository
    extends JpaRepository<ComponentRelationship, UUID> {

  List<ComponentRelationship> findAllByProjectId(UUID projectId);

  Optional<ComponentRelationship> findByRelationshipIdAndProjectId(
      UUID relationshipId, UUID projectId);

  boolean existsByProjectIdAndSourceComponentIdAndTargetComponentIdAndRelationshipType(
      UUID projectId, UUID sourceComponentId, UUID targetComponentId, String relationshipType);

  @Modifying
  @Query(
      "delete from ComponentRelationship relationship"
          + " where relationship.projectId = :projectId"
          + " and (relationship.sourceComponentId = :componentId"
          + " or relationship.targetComponentId = :componentId)")
  int deleteAllByProjectIdAndComponentId(
      @Param("projectId") UUID projectId, @Param("componentId") UUID componentId);
}
