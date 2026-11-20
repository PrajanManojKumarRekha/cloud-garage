package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ProjectIntegrationRepository
    extends JpaRepository<ProjectIntegration, UUID>, ProjectIntegrationStore {}
