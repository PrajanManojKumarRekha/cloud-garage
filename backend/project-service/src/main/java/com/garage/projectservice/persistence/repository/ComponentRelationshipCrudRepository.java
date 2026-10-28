package com.garage.projectservice.persistence.repository;

import com.garage.projectservice.domain.model.ComponentRelationship;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ComponentRelationshipCrudRepository
    extends JpaRepository<ComponentRelationship, UUID> {

  List<ComponentRelationship> findAllByProjectId(UUID projectId);

  boolean existsByProjectIdAndSourceComponentId(UUID projectId, UUID componentId);

  boolean existsByProjectIdAndTargetComponentId(UUID projectId, UUID componentId);
}
