package com.garage.projectservice.getproject.repository;

import com.garage.projectservice.domain.model.Project;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GetProjectRepository extends JpaRepository<Project, UUID> {

  Optional<Project> findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(
      UUID projectId, UUID ownerUserId);
}
