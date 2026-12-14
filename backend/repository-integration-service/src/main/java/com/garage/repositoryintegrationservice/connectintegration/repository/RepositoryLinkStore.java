package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import java.util.Optional;
import java.util.UUID;

public interface RepositoryLinkStore {

  Optional<CodeRepository> findFirstByProjectIdAndProvider(
      UUID projectId, SourceControlProvider provider);

  CodeRepository save(CodeRepository repository);
}
