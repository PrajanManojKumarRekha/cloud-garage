package com.garage.projectservice.deleterepository.repository;

import com.garage.projectservice.domain.model.ProjectComponent;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface DeleteProjectRepositoryComponentRepository
    extends JpaRepository<ProjectComponent, UUID> {

  boolean existsByRepositoryId(UUID repositoryId);
}
