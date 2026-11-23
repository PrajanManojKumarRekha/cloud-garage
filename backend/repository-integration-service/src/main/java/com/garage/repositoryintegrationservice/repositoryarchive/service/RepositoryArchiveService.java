package com.garage.repositoryintegrationservice.repositoryarchive.service;

import com.garage.repositoryintegrationservice.config.ArchiveProperties;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.repositoryaccess.RepositoryAccess;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

/**
 * Hands the Diagnosis Service one linked repository as a .tar.gz of an exact commit.
 *
 * <p>The archive is first stored in a temporary file, so every failure (wrong owner, unknown ref,
 * lost credential, too large, provider down) is known before a single byte is sent and becomes an
 * exact HTTP status. The file lives on the container's own disk and is deleted when the returned
 * stream is closed, or at once if anything fails.
 *
 * <p>Not transactional on purpose: the provider calls are slow network calls and must not hold a
 * database connection.
 */
@Service
public class RepositoryArchiveService {

  private final RepositoryAccess repositoryAccess;
  private final ArchiveProperties properties;
  private final Path spoolDirectory;

  @Autowired
  public RepositoryArchiveService(RepositoryAccess repositoryAccess, ArchiveProperties properties) {
    this(repositoryAccess, properties, Path.of(System.getProperty("java.io.tmpdir")));
  }

  RepositoryArchiveService(
      RepositoryAccess repositoryAccess, ArchiveProperties properties, Path spoolDirectory) {
    this.repositoryAccess = repositoryAccess;
    this.properties = properties;
    this.spoolDirectory = spoolDirectory;
  }

  /**
   * Checks ownership, resolves `ref` (the default branch when empty) to a commit and stores that
   * commit's archive. The caller must close the returned stream, which also deletes the file.
   */
  public Archive open(UUID projectId, UUID repositoryId, UUID ownerUserId, String ref) {
    RepositoryAccess.Access access = repositoryAccess.open(projectId, repositoryId, ownerUserId);
    String requested =
        ref == null || ref.isBlank() ? access.repository().getDefaultBranch() : ref.strip();
    String repositoryUrl = access.repository().getRepositoryUrl();
    String commitSha = access.provider().resolveRef(access.credential(), repositoryUrl, requested);

    Path file = createSpoolFile();
    boolean handedOver = false;
    try {
      try (OutputStream out = Files.newOutputStream(file)) {
        access
            .provider()
            .downloadArchive(
                access.credential(),
                repositoryUrl,
                commitSha,
                new RemoteFiles.ArchiveLimits(properties.maxBytes(), properties.timeout()),
                out);
      }
      long size = Files.size(file);
      InputStream body = Files.newInputStream(file, StandardOpenOption.DELETE_ON_CLOSE);
      handedOver = true;
      return new Archive(body, size, commitSha, requested, access.provider().name());
    } catch (IOException exception) {
      throw new ProviderCommunicationException("The archive could not be prepared", exception);
    } finally {
      if (!handedOver) {
        deleteQuietly(file);
      }
    }
  }

  private Path createSpoolFile() {
    try {
      return Files.createTempFile(spoolDirectory, "garage-archive-", ".tar.gz");
    } catch (IOException exception) {
      throw new ProviderCommunicationException("The archive could not be prepared", exception);
    }
  }

  private static void deleteQuietly(Path file) {
    try {
      Files.deleteIfExists(file);
    } catch (IOException ignored) {
      // Nothing more to do; the container's disk is cleared on restart.
    }
  }

  /** A stored archive: its bytes, size, the commit it is, the ref asked for and the provider. */
  public record Archive(
      InputStream body, long size, String commitSha, String resolvedRef, String provider) {}
}
