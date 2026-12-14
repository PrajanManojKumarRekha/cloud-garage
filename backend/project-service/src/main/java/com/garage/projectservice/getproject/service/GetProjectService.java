package com.garage.projectservice.getproject.service;

import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class GetProjectService {

  private final GetProjectRepository repository;

  public GetProjectService(GetProjectRepository repository) {
    this.repository = repository;
  }

  // get project by project id and owner user id
  @Transactional(readOnly = true)
  public ProjectResponse get(UUID projectId, UUID ownerUserId) {
    return repository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .map(ProjectResponse::from)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));
  }
}
