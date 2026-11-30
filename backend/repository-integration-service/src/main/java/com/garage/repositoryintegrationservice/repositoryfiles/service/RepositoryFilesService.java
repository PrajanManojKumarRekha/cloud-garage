package com.garage.repositoryintegrationservice.repositoryfiles.service;

import com.garage.repositoryintegrationservice.integrations.files.ProviderFiles;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.repositoryaccess.RepositoryAccess;
import com.garage.repositoryintegrationservice.repositoryfiles.dto.RepositoryFileContentResponse;
import com.garage.repositoryintegrationservice.repositoryfiles.dto.RepositoryFileListResponse;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

/**
 * Lists and reads the source files of a project's linked repository for the Diagnosis Service.
 *
 * <p>Not transactional on purpose: the ownership check and provider calls are slow network calls
 * and must not hold a database connection.
 */
@Service
public class RepositoryFilesService {

  static final int MAX_PATHS_PER_READ = 20;
  static final int MAX_RESPONSE_BYTES = 400 * 1024;
  static final Duration READ_BUDGET = Duration.ofSeconds(20);

  private final RepositoryAccess repositoryAccess;
  private final Duration readBudget;

  @Autowired
  public RepositoryFilesService(RepositoryAccess repositoryAccess) {
    this(repositoryAccess, READ_BUDGET);
  }

  RepositoryFilesService(RepositoryAccess repositoryAccess, Duration readBudget) {
    this.repositoryAccess = repositoryAccess;
    this.readBudget = readBudget;
  }

  public RepositoryFileListResponse list(UUID projectId, UUID repositoryId, UUID ownerUserId) {
    return list(projectId, repositoryId, ownerUserId, null);
  }

  /** The files on `ref` (a branch, tag or commit), or on the linked branch when it is null. */
  public RepositoryFileListResponse list(
      UUID projectId, UUID repositoryId, UUID ownerUserId, String ref) {
    checkRef(ref);
    RepositoryAccess.Access access = repositoryAccess.open(projectId, repositoryId, ownerUserId);
    String branch = branch(access, ref);
    RemoteFiles.Listing listing =
        access
            .provider()
            .listFiles(
                access.credential(),
                access.repository().getRepositoryUrl(),
                branch,
                RemoteFiles.Limits.standard());
    return new RepositoryFileListResponse(
        branch,
        listing.truncated(),
        listing.files().stream()
            .map(file -> new RepositoryFileListResponse.FileEntry(file.path(), file.size()))
            .toList());
  }

  public RepositoryFileContentResponse read(
      UUID projectId, UUID repositoryId, UUID ownerUserId, List<String> requestedPaths) {
    return read(projectId, repositoryId, ownerUserId, requestedPaths, null);
  }

  /** The files at `ref` (a branch, tag or commit), or on the linked branch when it is null. */
  public RepositoryFileContentResponse read(
      UUID projectId,
      UUID repositoryId,
      UUID ownerUserId,
      List<String> requestedPaths,
      String ref) {
    List<String> paths = validatedPaths(requestedPaths);
    checkRef(ref);
    RepositoryAccess.Access access = repositoryAccess.open(projectId, repositoryId, ownerUserId);
    String branch = branch(access, ref);
    long deadline = System.nanoTime() + readBudget.toNanos();
    int bytesUsed = 0;
    boolean stopped = false;
    List<RepositoryFileContentResponse.FileContent> files = new ArrayList<>();
    List<RepositoryFileContentResponse.SkippedFile> skipped = new ArrayList<>();
    for (String path : paths) {
      if (stopped) {
        skipped.add(
            new RepositoryFileContentResponse.SkippedFile(path, RemoteFiles.PROVIDER_ERROR));
        continue;
      }
      long remaining = deadline - System.nanoTime();
      if (remaining <= 0) {
        skipped.add(new RepositoryFileContentResponse.SkippedFile(path, RemoteFiles.TIME_LIMIT));
        continue;
      }
      RemoteFiles.Limits limits = limitsWithin(remaining);
      RemoteFiles.Content content;
      try {
        content =
            access
                .provider()
                .readFile(
                    access.credential(),
                    access.repository().getRepositoryUrl(),
                    branch,
                    path,
                    limits);
      } catch (ProviderCommunicationException exception) {
        // The provider is failing or too slow: keep what was read and stop calling it.
        stopped = true;
        skipped.add(
            new RepositoryFileContentResponse.SkippedFile(path, RemoteFiles.PROVIDER_ERROR));
        continue;
      }
      if (content.text() == null) {
        skipped.add(new RepositoryFileContentResponse.SkippedFile(path, content.skippedReason()));
        continue;
      }
      int size = content.text().getBytes(StandardCharsets.UTF_8).length;
      if (bytesUsed + size > MAX_RESPONSE_BYTES) {
        skipped.add(
            new RepositoryFileContentResponse.SkippedFile(path, RemoteFiles.RESPONSE_LIMIT));
        continue;
      }
      bytesUsed += size;
      files.add(new RepositoryFileContentResponse.FileContent(path, content.text()));
    }
    return new RepositoryFileContentResponse(files, skipped);
  }

  private static void checkRef(String ref) {
    if (ref != null) {
      ProviderFiles.requireSafeRef(ref);
    }
  }

  private static String branch(RepositoryAccess.Access access, String ref) {
    return ref != null ? ref : access.repository().getDefaultBranch();
  }

  /** At least one and at most MAX_PATHS_PER_READ distinct, safe paths, in the order given. */
  private static List<String> validatedPaths(List<String> requested) {
    if (requested == null || requested.isEmpty()) {
      throw new InvalidRequestException("At least one file path is required");
    }
    List<String> paths = new ArrayList<>(new LinkedHashSet<>(requested));
    if (paths.size() > MAX_PATHS_PER_READ) {
      throw new InvalidRequestException(
          "At most " + MAX_PATHS_PER_READ + " file paths can be read at once");
    }
    paths.forEach(RemoteFiles::requireSafePath);
    return paths;
  }

  private static RemoteFiles.Limits limitsWithin(long remainingNanos) {
    RemoteFiles.Limits standard = RemoteFiles.Limits.standard();
    Duration remaining = Duration.ofNanos(remainingNanos);
    return new RemoteFiles.Limits(
        standard.maxFiles(),
        standard.maxFileBytes(),
        remaining.compareTo(standard.timeBudget()) < 0 ? remaining : standard.timeBudget());
  }
}
