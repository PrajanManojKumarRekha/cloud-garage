package com.garage.projectservice.createcomponent.repository;

import com.garage.projectservice.domain.model.ProjectComponent;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ProjectComponentCrudRepository extends JpaRepository<ProjectComponent, UUID> {
  // JpaRepository provides the persistence operations for the create slice.

  List<ProjectComponent> findAllByProjectIdOrderByNameAscComponentIdAsc(UUID projectId);

  Optional<ProjectComponent> findByComponentIdAndProjectId(UUID componentId, UUID projectId);
}
