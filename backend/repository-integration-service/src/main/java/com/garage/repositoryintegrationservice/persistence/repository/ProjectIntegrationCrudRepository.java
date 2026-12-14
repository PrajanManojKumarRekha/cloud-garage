package com.garage.repositoryintegrationservice.persistence.repository;

import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

/** A project's connections to GitHub and Bitbucket. */
public interface ProjectIntegrationCrudRepository extends JpaRepository<ProjectIntegration, UUID> {

  /**
   * The project's one integration with this provider, active or not (reconnecting reuses the row,
   * so its integration id, which keys the stored credential, stays the same). Callers check {@link
   * ProjectIntegration#isActive()}.
   */
  Optional<ProjectIntegration> findByProjectIdAndProvider(
      UUID projectId, SourceControlProvider provider);
}
