package com.garage.projectservice.createrepository.repository;

import com.garage.projectservice.domain.model.CodeRepository;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ProjectRepositoryCrudRepository extends JpaRepository<CodeRepository, UUID> {
  // JpaRepository provides the persistence operations for the create slice.

  List<CodeRepository> findAllByProjectIdOrderByNameAscRepositoryIdAsc(UUID projectId);

  Optional<CodeRepository> findByRepositoryIdAndProjectId(UUID repositoryId, UUID projectId);
}
