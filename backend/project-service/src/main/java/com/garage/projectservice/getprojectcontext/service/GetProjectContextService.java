package com.garage.projectservice.getprojectcontext.service;

import com.garage.projectservice.api.dto.ComponentRelationshipResponse;
import com.garage.projectservice.api.dto.EnvironmentResponse;
import com.garage.projectservice.api.dto.IntegrationResponse;
import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextCodeRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextComponentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextEnvironmentRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextIntegrationRepository;
import com.garage.projectservice.getprojectcontext.repository.GetProjectContextRelationshipRepository;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class GetProjectContextService {

  private final GetProjectRepository repository;
  private final GetProjectContextCodeRepository codeRepositoryRepository;
  private final GetProjectContextComponentRepository componentRepository;
  private final GetProjectContextRelationshipRepository relationshipRepository;
  private final GetProjectContextEnvironmentRepository environmentRepository;
  private final GetProjectContextIntegrationRepository integrationRepository;

  public GetProjectContextService(
      GetProjectRepository repository,
      GetProjectContextCodeRepository codeRepositoryRepository,
      GetProjectContextComponentRepository componentRepository,
      GetProjectContextRelationshipRepository relationshipRepository,
      GetProjectContextEnvironmentRepository environmentRepository,
      GetProjectContextIntegrationRepository integrationRepository) {
    this.repository = repository;
    this.codeRepositoryRepository = codeRepositoryRepository;
    this.componentRepository = componentRepository;
    this.relationshipRepository = relationshipRepository;
    this.environmentRepository = environmentRepository;
    this.integrationRepository = integrationRepository;
  }

  @Transactional(readOnly = true)
  public ProjectContextResponse get(UUID projectId, UUID ownerUserId) {
    var project =
        repository
            .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId)
            .orElseThrow(() -> new ProjectNotFoundException(projectId));
    return new ProjectContextResponse(
        ProjectResponse.from(project),
        codeRepositoryRepository.findAllByProjectId(projectId).stream()
            .map(com.garage.projectservice.api.dto.RepositoryResponse::from)
            .toList(),
        componentRepository.findAllByProjectId(projectId).stream()
            .map(ProjectComponentResponse::from)
            .toList(),
        relationshipRepository.findAllByProjectId(projectId).stream()
            .map(ComponentRelationshipResponse::from)
            .toList(),
        environmentRepository.findAllByProjectId(projectId).stream()
            .map(EnvironmentResponse::from)
            .toList(),
        integrationRepository.findAllByProjectId(projectId).stream()
            .map(IntegrationResponse::from)
            .toList(),
        List.of());
  }
}
