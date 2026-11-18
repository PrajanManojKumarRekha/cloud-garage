package com.garage.projectservice.getprojectcontext.repository;

import com.garage.projectservice.domain.model.Project;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GetProjectContextProjectRepository extends JpaRepository<Project, UUID> {

  Optional<Project> findByProjectIdAndDeletedAtIsNull(UUID projectId);
}
