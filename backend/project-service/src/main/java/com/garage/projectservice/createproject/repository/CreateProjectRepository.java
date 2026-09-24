package com.garage.projectservice.createproject.repository;

import com.garage.projectservice.domain.model.Project;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface CreateProjectRepository extends JpaRepository<Project, UUID> {
  // Creation uses the inherited save operation only.
}
