package com.garage.repositoryintegrationservice.api.controllers;

import com.garage.repositoryintegrationservice.repositoryfiles.dto.RepositoryFileContentResponse;
import com.garage.repositoryintegrationservice.repositoryfiles.dto.RepositoryFileListResponse;
import com.garage.repositoryintegrationservice.repositoryfiles.service.RepositoryFilesService;
import java.util.List;
import java.util.UUID;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Source-file access for the Diagnosis Service only. These paths start with /internal, which the
 * API gateway has no route for, so they are reachable from inside the cluster but not by users.
 * Every call needs the shared X-Internal-Secret (see InternalAccessConfig).
 */
@RestController
@RequestMapping("/internal/v1/projects/{projectId}/repositories/{repositoryId}/files")
public class InternalRepositoryFilesController {

  private final RepositoryFilesService repositoryFilesService;

  public InternalRepositoryFilesController(RepositoryFilesService repositoryFilesService) {
    this.repositoryFilesService = repositoryFilesService;
  }

  @GetMapping
  RepositoryFileListResponse list(
      @PathVariable UUID projectId,
      @PathVariable UUID repositoryId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @RequestParam(required = false) String ref) {
    return repositoryFilesService.list(projectId, repositoryId, ownerUserId, ref);
  }

  /**
   * Repeated `path` parameters, taken as they are: a single `List` parameter would split a path
   * that contains a comma into two.
   */
  @GetMapping("/content")
  RepositoryFileContentResponse read(
      @PathVariable UUID projectId,
      @PathVariable UUID repositoryId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @RequestParam MultiValueMap<String, String> query) {
    List<String> paths = query.get("path");
    // `ref` is a branch, tag or commit; without it the linked branch is read.
    return repositoryFilesService.read(
        projectId, repositoryId, ownerUserId, paths, query.getFirst("ref"));
  }
}
