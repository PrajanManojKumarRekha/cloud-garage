package com.garage.repositoryintegrationservice.integrations.projects;

import java.util.UUID;

public interface ProjectMetadataStore {

  void saveRepository(UUID projectId, RepositoryMetadata repository);
}
