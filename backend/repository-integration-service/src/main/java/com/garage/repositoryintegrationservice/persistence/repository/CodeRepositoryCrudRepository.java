package com.garage.repositoryintegrationservice.persistence.repository;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

/** Repositories linked to projects. */
public interface CodeRepositoryCrudRepository extends JpaRepository<CodeRepository, UUID> {

  /**
   * The repository only if it is linked to this project, so a repository id taken from another
   * project is never found.
   */
  Optional<CodeRepository> findByRepositoryIdAndProjectId(UUID repositoryId, UUID projectId);

  /** Every repository linked to the project, oldest link first. */
  List<CodeRepository> findAllByProjectIdOrderByCreatedAtAscRepositoryIdAsc(UUID projectId);
}
