package com.garage.projectservice.api.controllers;

import com.garage.projectservice.api.dto.ComponentRelationshipResponse;
import com.garage.projectservice.createcomponentrelationship.dto.CreateComponentRelationshipRequest;
import com.garage.projectservice.createcomponentrelationship.service.CreateComponentRelationshipService;
import com.garage.projectservice.deletecomponentrelationship.service.DeleteComponentRelationshipService;
import jakarta.validation.Valid;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/{version}/projects/{projectId}/component-relationships")
public class ComponentRelationshipController {

  private final CreateComponentRelationshipService createComponentRelationshipService;
  private final DeleteComponentRelationshipService deleteComponentRelationshipService;

  public ComponentRelationshipController(
      CreateComponentRelationshipService createComponentRelationshipService,
      DeleteComponentRelationshipService deleteComponentRelationshipService) {
    this.createComponentRelationshipService = createComponentRelationshipService;
    this.deleteComponentRelationshipService = deleteComponentRelationshipService;
  }

  @PostMapping(version = "1")
  ResponseEntity<ComponentRelationshipResponse> create(
      @PathVariable UUID projectId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody CreateComponentRelationshipRequest request) {
    return ResponseEntity.status(HttpStatus.CREATED)
        .body(createComponentRelationshipService.create(projectId, ownerUserId, request));
  }

  @DeleteMapping(value = "/{relationshipId}", version = "1")
  ResponseEntity<Void> delete(
      @PathVariable UUID projectId,
      @PathVariable UUID relationshipId,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    deleteComponentRelationshipService.delete(projectId, relationshipId, ownerUserId);
    return ResponseEntity.noContent().build();
  }
}
