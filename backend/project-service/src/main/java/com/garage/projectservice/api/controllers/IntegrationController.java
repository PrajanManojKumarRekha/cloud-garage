package com.garage.projectservice.api.controllers;

import com.garage.projectservice.api.dto.AuthorizationUrlResponse;
import com.garage.projectservice.api.dto.IntegrationResponse;
import com.garage.projectservice.api.dto.LinkedRepositoryResponse;
import com.garage.projectservice.connectintegration.dto.CallbackRequest;
import com.garage.projectservice.connectintegration.dto.LinkRepositoryRequest;
import com.garage.projectservice.connectintegration.service.AuthorizeIntegrationService;
import com.garage.projectservice.connectintegration.service.CompleteIntegrationService;
import com.garage.projectservice.connectintegration.service.DisconnectIntegrationService;
import com.garage.projectservice.connectintegration.service.LinkRepositoryService;
import com.garage.projectservice.connectintegration.service.ListIntegrationsService;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/{version}/projects/{projectId}/integrations")
public class IntegrationController {

  private final AuthorizeIntegrationService authorizeIntegrationService;
  private final CompleteIntegrationService completeIntegrationService;
  private final LinkRepositoryService linkRepositoryService;
  private final DisconnectIntegrationService disconnectIntegrationService;
  private final ListIntegrationsService listIntegrationsService;

  public IntegrationController(
      AuthorizeIntegrationService authorizeIntegrationService,
      CompleteIntegrationService completeIntegrationService,
      LinkRepositoryService linkRepositoryService,
      DisconnectIntegrationService disconnectIntegrationService,
      ListIntegrationsService listIntegrationsService) {
    this.authorizeIntegrationService = authorizeIntegrationService;
    this.completeIntegrationService = completeIntegrationService;
    this.linkRepositoryService = linkRepositoryService;
    this.disconnectIntegrationService = disconnectIntegrationService;
    this.listIntegrationsService = listIntegrationsService;
  }

  @GetMapping(version = "1")
  List<IntegrationResponse> list(
      @PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    return listIntegrationsService.list(projectId, ownerUserId);
  }

  @PostMapping(value = "/{provider}/authorize", version = "1")
  AuthorizationUrlResponse authorize(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    return authorizeIntegrationService.authorize(projectId, ownerUserId, provider);
  }

  @PostMapping(value = "/{provider}/callback", version = "1")
  IntegrationResponse complete(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody CallbackRequest request) {
    return completeIntegrationService.complete(projectId, ownerUserId, provider, request);
  }

  @PutMapping(value = "/{provider}/repository", version = "1")
  LinkedRepositoryResponse link(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody LinkRepositoryRequest request) {
    return linkRepositoryService.link(projectId, ownerUserId, provider, request);
  }

  @DeleteMapping(value = "/{provider}", version = "1")
  ResponseEntity<Void> disconnect(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    disconnectIntegrationService.disconnect(projectId, ownerUserId, provider);
    return ResponseEntity.noContent().build();
  }
}
