package com.garage.projectservice.updaterepository.service;

import com.garage.projectservice.api.dto.RepositoryResponse;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import com.garage.projectservice.updaterepository.dto.UpdateRepositoryRequest;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class UpdateProjectRepositoryService {

  private final GetProjectRepository getProjectRepository;
  private final ProjectRepositoryCrudRepository repository;

  public UpdateProjectRepositoryService(
      GetProjectRepository getProjectRepository, ProjectRepositoryCrudRepository repository) {
    this.getProjectRepository = getProjectRepository;
    this.repository = repository;
  }

  @Transactional
  public RepositoryResponse update(
      UUID projectId, UUID repositoryId, UUID ownerUserId, UpdateRepositoryRequest request) {
    getProjectRepository
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
        .orElseThrow(() -> new ProjectNotFoundException(projectId));

    CodeRepository codeRepository =
        repository
            .findByRepositoryIdAndProjectId(repositoryId, projectId)
            .orElseThrow(() -> new RepositoryNotFoundException(repositoryId));
    codeRepository.update(
        request.isNamePresent() ? request.getName() : codeRepository.getName(),
        request.isRepositoryUrlPresent()
            ? request.getRepositoryUrl()
            : codeRepository.getRepositoryUrl(),
        request.isDefaultBranchPresent()
            ? request.getDefaultBranch()
            : codeRepository.getDefaultBranch());
    return RepositoryResponse.from(repository.save(codeRepository));
  }
}
