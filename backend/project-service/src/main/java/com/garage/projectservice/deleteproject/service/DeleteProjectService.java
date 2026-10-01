package com.garage.projectservice.deleteproject.service;

import com.garage.projectservice.deleteproject.repository.DeleteProjectRepository;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DeleteProjectService {

  private final DeleteProjectRepository repository;

  public DeleteProjectService(DeleteProjectRepository repository) {
    this.repository = repository;
  }

  @Transactional
  public void delete(UUID projectId, UUID ownerUserId) {
    Project project =
        repository
            .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
            .orElseThrow(() -> new ProjectNotFoundException(projectId));
    project.markDeleted();
    repository.save(project);
  }
}
