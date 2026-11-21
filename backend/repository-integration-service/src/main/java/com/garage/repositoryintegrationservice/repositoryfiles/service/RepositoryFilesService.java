package com.garage.repositoryintegrationservice.repositoryfiles.service;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialRefresher;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.integrations.projects.ProjectAccessClient;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.persistence.repository.CodeRepositoryCrudRepository;
import com.garage.repositoryintegrationservice.persistence.repository.ProjectIntegrationCrudRepository;
import com.garage.repositoryintegrationservice.repositoryfiles.dto.RepositoryFileContentResponse;
import com.garage.repositoryintegrationservice.repositoryfiles.dto.RepositoryFileListResponse;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryNotFoundException;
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

  private final ProjectAccessClient projectAccess;
  private final CodeRepositoryCrudRepository repositories;
  private final ProjectIntegrationCrudRepository integrations;
  private final RepositoryProviders providers;
  private final CredentialRefresher credentialRefresher;
  private final Duration readBudget;

  @Autowired
  public RepositoryFilesService(
      ProjectAccessClient projectAccess,
      CodeRepositoryCrudRepository repositories,
      ProjectIntegrationCrudRepository integrations,
      RepositoryProviders providers,
      CredentialRefresher credentialRefresher) {
    this(projectAccess, repositories, integrations, providers, credentialRefresher, READ_BUDGET);
  }

  RepositoryFilesService(
      ProjectAccessClient projectAccess,
      CodeRepositoryCrudRepository repositories,
      ProjectIntegrationCrudRepository integrations,
      RepositoryProviders providers,
      CredentialRefresher credentialRefresher,
      Duration readBudget) {
    this.projectAccess = projectAccess;
    this.repositories = repositories;
    this.integrations = integrations;
    this.providers = providers;
    this.credentialRefresher = credentialRefresher;
    this.readBudget = readBudget;
  }

  public RepositoryFileListResponse list(UUID projectId, UUID repositoryId, UUID ownerUserId) {
    Access access = access(projectId, repositoryId, ownerUserId);
    RemoteFiles.Listing listing =
        access
            .provider()
            .listFiles(
                access.credential(),
                access.repository().getRepositoryUrl(),
                access.repository().getDefaultBranch(),
                RemoteFiles.Limits.standard());
    return new RepositoryFileListResponse(
        access.repository().getDefaultBranch(),
        listing.truncated(),
        listing.files().stream()
            .map(file -> new RepositoryFileListResponse.FileEntry(file.path(), file.size()))
            .toList());
  }

  public RepositoryFileContentResponse read(
      UUID projectId, UUID repositoryId, UUID ownerUserId, List<String> requestedPaths) {
    List<String> paths = validatedPaths(requestedPaths);
    Access access = access(projectId, repositoryId, ownerUserId);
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
                    access.repository().getDefaultBranch(),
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

  /** Checks ownership first, then finds the repository and a usable credential for its provider. */
  private Access access(UUID projectId, UUID repositoryId, UUID ownerUserId) {
    projectAccess.requireOwned(projectId, ownerUserId);
    CodeRepository repository =
        repositories
            .findByRepositoryIdAndProjectId(repositoryId, projectId)
            .orElseThrow(() -> new RepositoryNotFoundException(repositoryId));
    RepositoryProvider provider = providers.get(repository.getProvider().toValue());
    UUID integrationId =
        integrations
            .findByProjectIdAndProvider(projectId, repository.getProvider())
            .filter(ProjectIntegration::isActive)
            .orElseThrow(RepositoryCredentialUnavailableException::new)
            .getIntegrationId();
    try {
      return new Access(
          repository, provider, credentialRefresher.freshCredential(integrationId, provider));
    } catch (IntegrationNotFoundException exception) {
      throw new RepositoryCredentialUnavailableException();
    } catch (InvalidRequestException exception) {
      // The provider refused to renew the stored connection (expired, revoked, no refresh token).
      throw new RepositoryCredentialUnavailableException(
          "The stored connection could not be renewed; reconnect the repository");
    }
  }

  private record Access(
      CodeRepository repository, RepositoryProvider provider, RepositoryCredential credential) {}
}
