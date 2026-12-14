package com.garage.projectservice.updateproject.repository;

import com.garage.projectservice.domain.model.Project;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface UpdateProjectRepository extends JpaRepository<Project, UUID> {

  Optional<Project> findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(
      UUID projectId, UUID ownerUserId);
}
