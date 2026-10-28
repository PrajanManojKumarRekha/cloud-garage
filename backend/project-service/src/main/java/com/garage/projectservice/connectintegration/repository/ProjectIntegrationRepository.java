package com.garage.projectservice.connectintegration.repository;

import com.garage.projectservice.domain.model.ProjectIntegration;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ProjectIntegrationRepository extends JpaRepository<ProjectIntegration, UUID> {

  Optional<ProjectIntegration> findByProjectIdAndIntegrationTypeAndProvider(
      UUID projectId, String integrationType, String provider);

  List<ProjectIntegration> findByProjectId(UUID projectId);
}
