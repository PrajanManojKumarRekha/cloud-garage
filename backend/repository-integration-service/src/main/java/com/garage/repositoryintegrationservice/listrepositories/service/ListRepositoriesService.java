package com.garage.repositoryintegrationservice.listrepositories.service;

import com.garage.repositoryintegrationservice.integrations.projects.ProjectAccessClient;
import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse;
import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse.LinkedRepository;
import com.garage.repositoryintegrationservice.persistence.repository.CodeRepositoryCrudRepository;
import java.util.UUID;
import org.springframework.stereotype.Service;

/**
 * Lists a project's linked repositories for the Diagnosis Service, which needs their ids before it
 * can read any files. Project Service no longer has them since SCRUM-115.
 *
 * <p>Not transactional: the ownership check is a network call and must not hold a database
 * connection, and the one query that follows runs in its own read.
 */
@Service
public class ListRepositoriesService {

  private final ProjectAccessClient projectAccess;
  private final CodeRepositoryCrudRepository repositories;

  public ListRepositoriesService(
      ProjectAccessClient projectAccess, CodeRepositoryCrudRepository repositories) {
    this.projectAccess = projectAccess;
    this.repositories = repositories;
  }

  public LinkedRepositoriesResponse list(UUID projectId, UUID ownerUserId) {
    projectAccess.requireOwned(projectId, ownerUserId);
    return new LinkedRepositoriesResponse(
        repositories.findAllByProjectIdOrderByCreatedAtAscRepositoryIdAsc(projectId).stream()
            .map(LinkedRepository::from)
            .toList());
  }
}
