package com.garage.projectservice.canaccessproject.service;

import com.garage.projectservice.api.dto.ProjectAccessResponse;
import com.garage.projectservice.canaccessproject.repository.CanAccessProjectRepository;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CanAccessProjectService {

  private final CanAccessProjectRepository projects;

  public CanAccessProjectService(CanAccessProjectRepository projects) {
    this.projects = projects;
  }

  @Transactional(readOnly = true)
  public ProjectAccessResponse canAccess(UUID projectId, UUID userId) {
    boolean allowed = projects.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, userId);
    return new ProjectAccessResponse(allowed);
  }
}
