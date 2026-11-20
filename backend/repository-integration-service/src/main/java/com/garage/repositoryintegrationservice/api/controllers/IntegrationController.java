package com.garage.repositoryintegrationservice.api.controllers;

import com.garage.repositoryintegrationservice.api.dto.AuthorizationUrlResponse;
import com.garage.repositoryintegrationservice.connectintegration.service.AuthorizationStarter;
import java.util.UUID;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/{version}/projects/{projectId}/integrations")
public class IntegrationController {

  private final AuthorizationStarter authorization;

  public IntegrationController(AuthorizationStarter authorization) {
    this.authorization = authorization;
  }

  @PostMapping(value = "/{provider}/authorize", version = "1")
  AuthorizationUrlResponse authorize(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    return authorization.authorize(projectId, ownerUserId, provider);
  }
}
