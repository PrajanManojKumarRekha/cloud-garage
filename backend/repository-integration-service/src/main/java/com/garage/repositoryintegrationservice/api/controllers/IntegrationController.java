package com.garage.repositoryintegrationservice.api.controllers;

import com.garage.repositoryintegrationservice.api.dto.AuthorizationUrlResponse;
import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import com.garage.repositoryintegrationservice.connectintegration.dto.CallbackRequest;
import com.garage.repositoryintegrationservice.connectintegration.service.AuthorizationStarter;
import com.garage.repositoryintegrationservice.connectintegration.service.IntegrationCompleter;
import jakarta.validation.Valid;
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
  private final IntegrationCompleter completion;

  public IntegrationController(
      AuthorizationStarter authorization, IntegrationCompleter completion) {
    this.authorization = authorization;
    this.completion = completion;
  }

  @PostMapping(value = "/{provider}/authorize", version = "1")
  AuthorizationUrlResponse authorize(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    return authorization.authorize(projectId, ownerUserId, provider);
  }

  @PostMapping(value = "/{provider}/callback", version = "1")
  IntegrationResponse complete(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @org.springframework.web.bind.annotation.RequestBody CallbackRequest request) {
    return completion.complete(projectId, ownerUserId, provider, request);
  }
}
