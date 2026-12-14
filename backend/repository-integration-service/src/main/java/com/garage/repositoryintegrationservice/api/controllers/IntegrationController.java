package com.garage.repositoryintegrationservice.api.controllers;

import com.garage.repositoryintegrationservice.api.dto.AuthorizationUrlResponse;
import com.garage.repositoryintegrationservice.api.dto.IntegrationResponse;
import com.garage.repositoryintegrationservice.api.dto.LinkedRepositoryResponse;
import com.garage.repositoryintegrationservice.connectintegration.dto.CallbackRequest;
import com.garage.repositoryintegrationservice.connectintegration.dto.LinkRepositoryRequest;
import com.garage.repositoryintegrationservice.connectintegration.service.AuthorizationStarter;
import com.garage.repositoryintegrationservice.connectintegration.service.IntegrationCompleter;
import com.garage.repositoryintegrationservice.connectintegration.service.IntegrationDisconnector;
import com.garage.repositoryintegrationservice.connectintegration.service.IntegrationLister;
import com.garage.repositoryintegrationservice.connectintegration.service.RepositoryLinker;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/{version}/projects/{projectId}/integrations")
public class IntegrationController {

  private final AuthorizationStarter authorization;
  private final IntegrationCompleter completion;
  private final IntegrationLister listing;
  private final IntegrationDisconnector disconnection;
  private final RepositoryLinker repositoryLinking;

  public IntegrationController(
      AuthorizationStarter authorization,
      IntegrationCompleter completion,
      IntegrationLister listing,
      IntegrationDisconnector disconnection,
      RepositoryLinker repositoryLinking) {
    this.authorization = authorization;
    this.completion = completion;
    this.listing = listing;
    this.disconnection = disconnection;
    this.repositoryLinking = repositoryLinking;
  }

  @GetMapping(version = "1")
  List<IntegrationResponse> list(
      @PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    return listing.list(projectId, ownerUserId);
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

  @DeleteMapping(value = "/{provider}", version = "1")
  ResponseEntity<Void> disconnect(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    disconnection.disconnect(projectId, ownerUserId, provider);
    return ResponseEntity.noContent().build();
  }

  @PutMapping(value = "/{provider}/repository", version = "1")
  LinkedRepositoryResponse link(
      @PathVariable UUID projectId,
      @PathVariable String provider,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @org.springframework.web.bind.annotation.RequestBody LinkRepositoryRequest request) {
    return repositoryLinking.link(projectId, ownerUserId, provider, request);
  }
}
