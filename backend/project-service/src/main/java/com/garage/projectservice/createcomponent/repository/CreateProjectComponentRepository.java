package com.garage.projectservice.createcomponent.repository;

import com.garage.projectservice.domain.model.ProjectComponent;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface CreateProjectComponentRepository extends JpaRepository<ProjectComponent, UUID> {
  // JpaRepository provides the persistence operations for the create slice.
}
