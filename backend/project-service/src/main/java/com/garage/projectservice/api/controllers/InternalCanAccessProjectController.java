package com.garage.projectservice.api.controllers;

import com.garage.projectservice.api.dto.ProjectAccessResponse;
import com.garage.projectservice.canaccessproject.service.CanAccessProjectService;
import java.util.UUID;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Internal-only ownership check for other Garage services. Callers must send {@code
 * X-Internal-Secret}; the user id is supplied explicitly as {@code userId} (not {@code X-User-Id})
 * so this endpoint does not trust client identity headers.
 */
@RestController
@RequestMapping("/internal/v1/projects")
public class InternalCanAccessProjectController {

  private final CanAccessProjectService canAccessProjectService;

  public InternalCanAccessProjectController(CanAccessProjectService canAccessProjectService) {
    this.canAccessProjectService = canAccessProjectService;
  }

  @GetMapping("/{projectId}/can-access")
  ProjectAccessResponse canAccessProject(@PathVariable UUID projectId, @RequestParam UUID userId) {
    return canAccessProjectService.canAccess(projectId, userId);
  }
}
