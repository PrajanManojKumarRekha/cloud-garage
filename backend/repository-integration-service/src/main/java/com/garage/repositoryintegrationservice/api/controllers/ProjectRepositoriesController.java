package com.garage.repositoryintegrationservice.api.controllers;

import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse;
import com.garage.repositoryintegrationservice.listrepositories.service.ListRepositoriesService;
import java.util.UUID;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * The browser's view of a project's linked repositories, reached through the API Gateway's
 * integrations route. Same data and shape as the internal endpoint the Diagnosis Service reads;
 * Project Service stopped serving it in SCRUM-115.
 */
@RestController
@RequestMapping("/api/{version}/projects/{projectId}/integrations/repositories")
public class ProjectRepositoriesController {

  private final ListRepositoriesService listRepositoriesService;

  public ProjectRepositoriesController(ListRepositoriesService listRepositoriesService) {
    this.listRepositoriesService = listRepositoriesService;
  }

  @GetMapping(version = "1")
  LinkedRepositoriesResponse list(
      @PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    return listRepositoriesService.list(projectId, ownerUserId);
  }
}
