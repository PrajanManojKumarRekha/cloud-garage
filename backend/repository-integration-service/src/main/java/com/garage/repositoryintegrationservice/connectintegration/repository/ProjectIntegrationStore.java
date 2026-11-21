package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface ProjectIntegrationStore {

  Optional<ProjectIntegration> findByProjectIdAndProvider(
      UUID projectId, SourceControlProvider provider);

  List<ProjectIntegration> findByProjectId(UUID projectId);

  ProjectIntegration save(ProjectIntegration integration);
}
