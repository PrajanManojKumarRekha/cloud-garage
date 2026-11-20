package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import java.util.Optional;
import java.util.UUID;

public interface ProjectIntegrationStore {

  Optional<ProjectIntegration> findByProjectIdAndProvider(
      UUID projectId, SourceControlProvider provider);

  ProjectIntegration save(ProjectIntegration integration);
}
