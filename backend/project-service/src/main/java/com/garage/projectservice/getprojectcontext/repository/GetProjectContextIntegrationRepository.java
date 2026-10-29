package com.garage.projectservice.getprojectcontext.repository;

import com.garage.projectservice.domain.model.ProjectIntegration;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GetProjectContextIntegrationRepository
    extends JpaRepository<ProjectIntegration, UUID> {

  List<ProjectIntegration> findAllByProjectId(UUID projectId);
}
