package com.garage.projectservice.connectintegration.repository;

import com.garage.projectservice.domain.model.Project;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface IntegrationProjectRepository extends JpaRepository<Project, UUID> {

  boolean existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(UUID projectId, UUID ownerUserId);
}
