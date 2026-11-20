package com.garage.repositoryintegrationservice.api.controllers;

import com.garage.repositoryintegrationservice.listrepositories.dto.LinkedRepositoriesResponse;
import com.garage.repositoryintegrationservice.listrepositories.service.ListRepositoriesService;
import java.util.UUID;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

/**
 * The repositories linked to a project, for the Diagnosis Service only. Like every /internal path
 * it needs the shared X-Internal-Secret and has no route through the API gateway.
 */
@RestController
public class InternalProjectRepositoriesController {

  private final ListRepositoriesService listRepositoriesService;

  public InternalProjectRepositoriesController(ListRepositoriesService listRepositoriesService) {
    this.listRepositoriesService = listRepositoriesService;
  }

  @GetMapping("/internal/v1/projects/{projectId}/repositories")
  LinkedRepositoriesResponse list(
      @PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    return listRepositoriesService.list(projectId, ownerUserId);
  }
}
