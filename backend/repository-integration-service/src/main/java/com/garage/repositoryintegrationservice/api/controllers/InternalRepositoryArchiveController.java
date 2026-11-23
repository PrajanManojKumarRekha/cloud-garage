package com.garage.repositoryintegrationservice.api.controllers;

import com.garage.repositoryintegrationservice.repositoryarchive.service.RepositoryArchiveService;
import java.util.UUID;
import org.springframework.core.io.InputStreamResource;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Repository download for the Diagnosis Service only, so it can build and measure the user's real
 * code. Like the file reads, these paths start with /internal (no API gateway route) and need the
 * shared X-Internal-Secret.
 */
@RestController
@RequestMapping("/internal/v1/projects/{projectId}/repositories/{repositoryId}/archive")
public class InternalRepositoryArchiveController {

  static final String COMMIT_SHA_HEADER = "X-Garage-Commit-Sha";
  static final String RESOLVED_REF_HEADER = "X-Garage-Resolved-Ref";
  static final String PROVIDER_HEADER = "X-Garage-Provider";

  private static final MediaType GZIP = MediaType.parseMediaType("application/gzip");

  private final RepositoryArchiveService repositoryArchiveService;

  public InternalRepositoryArchiveController(RepositoryArchiveService repositoryArchiveService) {
    this.repositoryArchiveService = repositoryArchiveService;
  }

  /**
   * `ref` is a branch, tag or commit id and defaults to the repository's default branch. The body
   * is the .tar.gz of exactly the commit named in X-Garage-Commit-Sha.
   */
  @GetMapping
  ResponseEntity<InputStreamResource> download(
      @PathVariable UUID projectId,
      @PathVariable UUID repositoryId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @RequestParam(required = false) String ref) {
    RepositoryArchiveService.Archive archive =
        repositoryArchiveService.open(projectId, repositoryId, ownerUserId, ref);
    // Closing the stream, which Spring does once the body is written, deletes the stored file.
    return ResponseEntity.ok()
        .contentType(GZIP)
        .contentLength(archive.size())
        .header(COMMIT_SHA_HEADER, archive.commitSha())
        .header(RESOLVED_REF_HEADER, archive.resolvedRef())
        .header(PROVIDER_HEADER, archive.provider())
        .body(new InputStreamResource(archive.body()));
  }
}
