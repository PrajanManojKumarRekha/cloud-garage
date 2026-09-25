package com.garage.projectservice.createproject.service;

import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.createproject.dto.CreateProjectRequest;
import com.garage.projectservice.createproject.repository.CreateProjectRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CreateProjectService {

  private final CreateProjectRepository repository;

  public CreateProjectService(CreateProjectRepository repository) {
    this.repository = repository;
  }

  @Transactional
  public ProjectResponse create(UUID ownerUserId, CreateProjectRequest request) {
    Project project =
        new Project(
            ownerUserId,
            request.name(),
            request.description(),
            ArchitectureType.fromValue(request.architectureType()));
    return ProjectResponse.from(repository.save(project));
  }
}
