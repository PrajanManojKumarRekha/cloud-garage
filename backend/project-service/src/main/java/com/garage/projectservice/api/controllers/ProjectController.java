package com.garage.projectservice.api.controllers;

import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.createproject.dto.CreateProjectRequest;
import com.garage.projectservice.createproject.service.CreateProjectService;
import com.garage.projectservice.getproject.service.GetProjectService;
import jakarta.validation.Valid;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/{version}/projects")
public class ProjectController {

  private final CreateProjectService createProjectService;
  private final GetProjectService getProjectService;

  public ProjectController(
      CreateProjectService createProjectService, GetProjectService getProjectService) {
    this.createProjectService = createProjectService;
    this.getProjectService = getProjectService;
  }

  @PostMapping(version = "1")
  ResponseEntity<ProjectResponse> create(
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody CreateProjectRequest request) {
    return ResponseEntity.status(HttpStatus.CREATED)
        .body(createProjectService.create(ownerUserId, request));
  }

  @GetMapping(value = "/{projectId}", version = "1")
  ProjectResponse get(@PathVariable UUID projectId) {
    return getProjectService.get(projectId);
  }
}
