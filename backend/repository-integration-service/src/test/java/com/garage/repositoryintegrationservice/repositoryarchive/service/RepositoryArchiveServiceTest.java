package com.garage.repositoryintegrationservice.repositoryarchive.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.repositoryintegrationservice.config.ArchiveProperties;
import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.repositoryaccess.RepositoryAccess;
import com.garage.repositoryintegrationservice.shared.exceptions.ArchiveTooLargeException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RefNotFoundException;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.UUID;
import java.util.stream.Stream;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.api.io.TempDir;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class RepositoryArchiveServiceTest {

  private static final String URL = "https://github.com/team/app";
  private static final String SHA = "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d";
  private static final byte[] ARCHIVE = "tarball-bytes".getBytes(StandardCharsets.UTF_8);

  private final UUID projectId = UUID.randomUUID();
  private final UUID repositoryId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();
  private final RepositoryCredential credential =
      new RepositoryCredential("github", "gho_token", null, null);
  private final CodeRepository repository =
      new CodeRepository(projectId, SourceControlProvider.GITHUB, "app", URL, "main");
  private final ArchiveProperties properties = new ArchiveProperties(1024L, Duration.ofSeconds(30));

  @TempDir private Path spool;

  @Mock private RepositoryAccess repositoryAccess;
  @Mock private RepositoryProvider provider;

  private RepositoryArchiveService service;

  @BeforeEach
  void setUp() {
    service = new RepositoryArchiveService(repositoryAccess, properties, spool);
  }

  private void givenAccess() {
    when(repositoryAccess.open(projectId, repositoryId, ownerId))
        .thenReturn(new RepositoryAccess.Access(repository, provider, credential));
  }

  private void givenResolvedAndDownloaded() {
    givenAccess();
    when(provider.resolveRef(eq(credential), eq(URL), anyString())).thenReturn(SHA);
    when(provider.name()).thenReturn("github");
    doAnswer(
            invocation -> {
              OutputStream out = invocation.getArgument(4);
              out.write(ARCHIVE);
              return null;
            })
        .when(provider)
        .downloadArchive(eq(credential), eq(URL), eq(SHA), any(), any());
  }

  private long spoolFiles() throws IOException {
    try (Stream<Path> files = Files.list(spool)) {
      return files.count();
    }
  }

  @Test
  void storesTheArchiveOfTheResolvedCommit() throws IOException {
    givenResolvedAndDownloaded();

    RepositoryArchiveService.Archive archive =
        service.open(projectId, repositoryId, ownerId, "release");

    assertThat(archive.commitSha()).isEqualTo(SHA);
    assertThat(archive.resolvedRef()).isEqualTo("release");
    assertThat(archive.provider()).isEqualTo("github");
    assertThat(archive.size()).isEqualTo(ARCHIVE.length);
    assertThat(archive.body().readAllBytes()).isEqualTo(ARCHIVE);
    verify(provider).resolveRef(credential, URL, "release");
    archive.body().close();
  }

  @Test
  void leavesNoFileBehindOnceTheStreamIsRead() throws IOException {
    givenResolvedAndDownloaded();

    RepositoryArchiveService.Archive archive = service.open(projectId, repositoryId, ownerId, "x");
    // The platform decides whether the file goes at open (Linux, macOS) or at close (Windows), but
    // the bytes stay readable until the stream is closed either way.
    assertThat(archive.body().readAllBytes()).isEqualTo(ARCHIVE);
    archive.body().close();

    assertThat(spoolFiles()).isZero();
  }

  @Test
  void usesTheDefaultBranchWhenNoRefIsGiven() throws IOException {
    givenResolvedAndDownloaded();

    RepositoryArchiveService.Archive withNull =
        service.open(projectId, repositoryId, ownerId, null);
    RepositoryArchiveService.Archive withBlank =
        service.open(projectId, repositoryId, ownerId, "  ");

    assertThat(withNull.resolvedRef()).isEqualTo("main");
    assertThat(withBlank.resolvedRef()).isEqualTo("main");
    withNull.body().close();
    withBlank.body().close();
  }

  @Test
  void downloadsWithTheConfiguredLimitsAndNothingElse() throws IOException {
    givenResolvedAndDownloaded();

    service.open(projectId, repositoryId, ownerId, "main").body().close();

    ArgumentCaptor<RemoteFiles.ArchiveLimits> limits =
        ArgumentCaptor.forClass(RemoteFiles.ArchiveLimits.class);
    verify(provider).downloadArchive(eq(credential), eq(URL), eq(SHA), limits.capture(), any());
    assertThat(limits.getValue().maxBytes()).isEqualTo(1024L);
    assertThat(limits.getValue().timeBudget()).isEqualTo(Duration.ofSeconds(30));
  }

  @Test
  void aWrongOwnerNeverReachesTheProvider() throws IOException {
    when(repositoryAccess.open(projectId, repositoryId, ownerId))
        .thenThrow(new ProjectNotFoundException());

    assertThatThrownBy(() -> service.open(projectId, repositoryId, ownerId, "main"))
        .isInstanceOf(ProjectNotFoundException.class);

    verifyNoInteractions(provider);
    assertThat(spoolFiles()).isZero();
  }

  @Test
  void anUnknownRefStoresNothing() throws IOException {
    givenAccess();
    when(provider.resolveRef(credential, URL, "nope")).thenThrow(new RefNotFoundException());

    assertThatThrownBy(() -> service.open(projectId, repositoryId, ownerId, "nope"))
        .isInstanceOf(RefNotFoundException.class);

    verify(provider, never()).downloadArchive(any(), anyString(), anyString(), any(), any());
    assertThat(spoolFiles()).isZero();
  }

  @Test
  void aTooLargeArchiveLeavesNoFileBehind() throws IOException {
    givenAccess();
    when(provider.resolveRef(credential, URL, "main")).thenReturn(SHA);
    doThrow(new ArchiveTooLargeException(1024L))
        .when(provider)
        .downloadArchive(eq(credential), eq(URL), eq(SHA), any(), any());

    assertThatThrownBy(() -> service.open(projectId, repositoryId, ownerId, "main"))
        .isInstanceOf(ArchiveTooLargeException.class);

    assertThat(spoolFiles()).isZero();
  }

  @Test
  void aProviderFailureMidDownloadLeavesNoFileBehind() throws IOException {
    givenAccess();
    when(provider.resolveRef(credential, URL, "main")).thenReturn(SHA);
    doAnswer(
            invocation -> {
              OutputStream out = invocation.getArgument(4);
              out.write(ARCHIVE);
              throw new ProviderCommunicationException("cut off", null);
            })
        .when(provider)
        .downloadArchive(eq(credential), eq(URL), eq(SHA), any(), any());

    assertThatThrownBy(() -> service.open(projectId, repositoryId, ownerId, "main"))
        .isInstanceOf(ProviderCommunicationException.class);

    assertThat(spoolFiles()).isZero();
  }

  @Test
  void aSpoolDirectoryThatCannotBeWrittenIsAProviderFailure() {
    givenAccess();
    when(provider.resolveRef(credential, URL, "main")).thenReturn(SHA);
    RepositoryArchiveService broken =
        new RepositoryArchiveService(repositoryAccess, properties, spool.resolve("missing"));

    assertThatThrownBy(() -> broken.open(projectId, repositoryId, ownerId, "main"))
        .isInstanceOf(ProviderCommunicationException.class);
  }
}
