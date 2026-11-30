package com.garage.repositoryintegrationservice.repositoryfiles.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialRefresher;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.integrations.projects.ProjectAccessClient;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.persistence.repository.CodeRepositoryCrudRepository;
import com.garage.repositoryintegrationservice.persistence.repository.ProjectIntegrationCrudRepository;
import com.garage.repositoryintegrationservice.repositoryaccess.RepositoryAccess;
import com.garage.repositoryintegrationservice.repositoryfiles.dto.RepositoryFileContentResponse;
import com.garage.repositoryintegrationservice.repositoryfiles.dto.RepositoryFileListResponse;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryNotFoundException;
import java.time.Duration;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.stream.IntStream;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class RepositoryFilesServiceTest {

  private static final String URL = "https://github.com/team/app";

  private final UUID projectId = UUID.randomUUID();
  private final UUID repositoryId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();
  private final UUID integrationId = UUID.randomUUID();
  private final RepositoryCredential credential =
      new RepositoryCredential("github", "secret-token", null, null);
  private final CodeRepository repository =
      new CodeRepository(projectId, SourceControlProvider.GITHUB, "app", URL, "develop");

  @Mock private ProjectAccessClient projectAccess;
  @Mock private CodeRepositoryCrudRepository repositories;
  @Mock private ProjectIntegrationCrudRepository integrations;
  @Mock private RepositoryProviders providers;
  @Mock private RepositoryProvider provider;
  @Mock private CredentialRefresher credentialRefresher;

  private RepositoryFilesService service;

  @BeforeEach
  void setUp() {
    service = serviceWithBudget(RepositoryFilesService.READ_BUDGET);
  }

  private RepositoryFilesService serviceWithBudget(Duration budget) {
    return new RepositoryFilesService(
        new RepositoryAccess(
            projectAccess, repositories, integrations, providers, credentialRefresher),
        budget);
  }

  private void givenRepository() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github")).thenReturn(provider);
  }

  private void givenRepositoryAndCredential() {
    givenRepository();
    givenIntegration(true);
    when(credentialRefresher.freshCredential(integrationId, provider)).thenReturn(credential);
  }

  private void givenIntegration(boolean active) {
    ProjectIntegration integration =
        new ProjectIntegration(projectId, SourceControlProvider.GITHUB);
    ReflectionTestUtils.setField(integration, "integrationId", integrationId);
    if (!active) {
      integration.deactivate();
    }
    when(integrations.findByProjectIdAndProvider(projectId, SourceControlProvider.GITHUB))
        .thenReturn(Optional.of(integration));
  }

  private void givenFile(String path, RemoteFiles.Content content) {
    when(provider.readFile(eq(credential), eq(URL), eq("develop"), eq(path), any()))
        .thenReturn(content);
  }

  // --- listing ---

  @Test
  void listsFilesOnTheDefaultBranch() {
    givenRepositoryAndCredential();
    when(provider.listFiles(eq(credential), eq(URL), eq("develop"), any()))
        .thenReturn(
            new RemoteFiles.Listing(List.of(new RemoteFiles.Entry("src/app.py", 120)), true));

    RepositoryFileListResponse response = service.list(projectId, repositoryId, ownerId);

    assertThat(response.ref()).isEqualTo("develop");
    assertThat(response.truncated()).isTrue();
    assertThat(response.files())
        .containsExactly(new RepositoryFileListResponse.FileEntry("src/app.py", 120));
    assertThat(response.toString()).doesNotContain("secret-token");
  }

  @Test
  void checksOwnershipBeforeAnythingElse() {
    doThrow(new ProjectNotFoundException()).when(projectAccess).requireOwned(projectId, ownerId);

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(ProjectNotFoundException.class);
    verifyNoInteractions(repositories, integrations, credentialRefresher, provider);
  }

  @Test
  void stopsWhenOwnershipCannotBeChecked() {
    doThrow(new ProjectServiceUnavailableException("down", null))
        .when(projectAccess)
        .requireOwned(projectId, ownerId);

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(ProjectServiceUnavailableException.class);
    verifyNoInteractions(repositories, integrations, credentialRefresher, provider);
  }

  @Test
  void treatsARepositoryOfAnotherProjectAsNotFound() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryNotFoundException.class);
    verifyNoInteractions(credentialRefresher);
  }

  @Test
  void reportsAMissingIntegrationAsCredentialUnavailable() {
    givenRepository();
    when(integrations.findByProjectIdAndProvider(projectId, SourceControlProvider.GITHUB))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
    verifyNoInteractions(credentialRefresher);
  }

  @Test
  void reportsAnInactiveIntegrationAsCredentialUnavailable() {
    givenRepository();
    givenIntegration(false);

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
    verifyNoInteractions(credentialRefresher);
  }

  @Test
  void reportsAMissingStoredCredentialAsCredentialUnavailable() {
    givenRepository();
    givenIntegration(true);
    when(credentialRefresher.freshCredential(integrationId, provider))
        .thenThrow(new IntegrationNotFoundException());

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
  }

  @Test
  void asksForAReconnectWhenTheStoredConnectionCannotBeRenewed() {
    givenRepository();
    givenIntegration(true);
    when(credentialRefresher.freshCredential(integrationId, provider))
        .thenThrow(new InvalidRequestException("The connection has expired; reconnect"));

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class)
        .hasMessageContaining("reconnect the repository");
  }

  @Test
  void passesARenewalOutageOnAsAProviderFailure() {
    givenRepository();
    givenIntegration(true);
    when(credentialRefresher.freshCredential(integrationId, provider))
        .thenThrow(new ProviderCommunicationException("down", null));

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void keepsAnUnsupportedProviderAsABadRequest() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github"))
        .thenThrow(new InvalidRequestException("Unsupported repository provider"));

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(InvalidRequestException.class)
        .hasMessageContaining("Unsupported");
    verifyNoInteractions(credentialRefresher);
  }

  @Test
  void passesAProviderFailureOn() {
    givenRepositoryAndCredential();
    when(provider.listFiles(any(), anyString(), anyString(), any()))
        .thenThrow(new ProviderCommunicationException("down", null));

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void listsFilesOnTheRefAskedFor() {
    givenRepositoryAndCredential();
    when(provider.listFiles(eq(credential), eq(URL), eq("feature/x"), any()))
        .thenReturn(new RemoteFiles.Listing(List.of(new RemoteFiles.Entry("app.py", 3)), false));

    RepositoryFileListResponse response =
        service.list(projectId, repositoryId, ownerId, "feature/x");

    assertThat(response.ref()).isEqualTo("feature/x");
    assertThat(response.files())
        .containsExactly(new RepositoryFileListResponse.FileEntry("app.py", 3));
  }

  @Test
  void refusesAnUnsafeRef() {
    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId, "--upload-pack=x"))
        .isInstanceOf(InvalidRequestException.class);
  }

  // --- reading ---

  @Test
  void readsFilesAndReportsTheOnesLeftOut() {
    givenRepositoryAndCredential();
    givenFile("a.py", RemoteFiles.Content.text("print('a')"));
    givenFile("big.txt", RemoteFiles.Content.skipped(RemoteFiles.TOO_LARGE));
    givenFile("gone.py", RemoteFiles.Content.skipped(RemoteFiles.NOT_FOUND));

    RepositoryFileContentResponse response =
        service.read(projectId, repositoryId, ownerId, List.of("a.py", "big.txt", "gone.py"));

    assertThat(response.files())
        .containsExactly(new RepositoryFileContentResponse.FileContent("a.py", "print('a')"));
    assertThat(response.skipped())
        .containsExactly(
            new RepositoryFileContentResponse.SkippedFile("big.txt", RemoteFiles.TOO_LARGE),
            new RepositoryFileContentResponse.SkippedFile("gone.py", RemoteFiles.NOT_FOUND));
    assertThat(response.toString()).doesNotContain("secret-token");
  }

  @Test
  void readsFilesOnTheRefAskedFor() {
    givenRepositoryAndCredential();
    when(provider.readFile(eq(credential), eq(URL), eq("feature/x"), eq("a.py"), any()))
        .thenReturn(RemoteFiles.Content.text("print('x')"));

    RepositoryFileContentResponse response =
        service.read(projectId, repositoryId, ownerId, List.of("a.py"), "feature/x");

    assertThat(response.files())
        .containsExactly(new RepositoryFileContentResponse.FileContent("a.py", "print('x')"));
  }

  @Test
  void readsADuplicatedPathOnce() {
    givenRepositoryAndCredential();
    givenFile("a.py", RemoteFiles.Content.text("x"));

    RepositoryFileContentResponse response =
        service.read(projectId, repositoryId, ownerId, List.of("a.py", "a.py"));

    assertThat(response.files()).hasSize(1);
    verify(provider).readFile(any(), anyString(), anyString(), eq("a.py"), any());
  }

  @Test
  void requiresAtLeastOnePath() {
    assertThatThrownBy(() -> service.read(projectId, repositoryId, ownerId, null))
        .isInstanceOf(InvalidRequestException.class);
    assertThatThrownBy(() -> service.read(projectId, repositoryId, ownerId, List.of()))
        .isInstanceOf(InvalidRequestException.class);
  }

  @Test
  void refusesMoreThanTwentyPaths() {
    List<String> tooMany = IntStream.rangeClosed(1, 21).mapToObj(i -> "f" + i).toList();

    assertThatThrownBy(() -> service.read(projectId, repositoryId, ownerId, tooMany))
        .isInstanceOf(InvalidRequestException.class);
    verifyNoInteractions(provider, credentialRefresher);
  }

  @Test
  void rejectsAnUnsafePathBeforeTouchingAnythingElse() {
    assertThatThrownBy(
            () -> service.read(projectId, repositoryId, ownerId, List.of("ok.py", "../secret")))
        .isInstanceOf(InvalidRequestException.class);
    verifyNoInteractions(projectAccess, repositories, credentialRefresher, provider);
  }

  @Test
  void leavesOutFilesThatWouldPassTheResponseSizeLimit() {
    givenRepositoryAndCredential();
    String large = "x".repeat(RepositoryFilesService.MAX_RESPONSE_BYTES - 10);
    givenFile("one.txt", RemoteFiles.Content.text(large));
    givenFile("two.txt", RemoteFiles.Content.text("y".repeat(11)));
    givenFile("three.txt", RemoteFiles.Content.text("z"));

    RepositoryFileContentResponse response =
        service.read(projectId, repositoryId, ownerId, List.of("one.txt", "two.txt", "three.txt"));

    assertThat(response.files()).extracting("path").containsExactly("one.txt", "three.txt");
    assertThat(response.skipped())
        .containsExactly(
            new RepositoryFileContentResponse.SkippedFile("two.txt", RemoteFiles.RESPONSE_LIMIT));
  }

  @Test
  void countsBytesNotCharacters() {
    givenRepositoryAndCredential();
    // "é" is two bytes in UTF-8, so this is just over the limit although it is under it in
    // characters.
    givenFile(
        "accents.txt",
        RemoteFiles.Content.text("é".repeat(RepositoryFilesService.MAX_RESPONSE_BYTES / 2 + 1)));

    RepositoryFileContentResponse response =
        service.read(projectId, repositoryId, ownerId, List.of("accents.txt"));

    assertThat(response.files()).isEmpty();
    assertThat(response.skipped()).hasSize(1);
  }

  @Test
  void keepsWhatWasReadAndStopsCallingAFailingProvider() {
    givenRepositoryAndCredential();
    givenFile("a.py", RemoteFiles.Content.text("a"));
    when(provider.readFile(eq(credential), eq(URL), eq("develop"), eq("b.py"), any()))
        .thenThrow(new ProviderCommunicationException("slow", null));

    RepositoryFileContentResponse response =
        service.read(projectId, repositoryId, ownerId, List.of("a.py", "b.py", "c.py"));

    assertThat(response.files()).extracting("path").containsExactly("a.py");
    assertThat(response.skipped())
        .containsExactly(
            new RepositoryFileContentResponse.SkippedFile("b.py", RemoteFiles.PROVIDER_ERROR),
            new RepositoryFileContentResponse.SkippedFile("c.py", RemoteFiles.PROVIDER_ERROR));
    verify(provider, never()).readFile(any(), anyString(), anyString(), eq("c.py"), any());
  }

  @Test
  void stopsReadingWhenTheRequestsTimeBudgetIsSpent() {
    service = serviceWithBudget(Duration.ofNanos(-1));
    givenRepositoryAndCredential();

    RepositoryFileContentResponse response =
        service.read(projectId, repositoryId, ownerId, List.of("a.py", "b.py"));

    assertThat(response.files()).isEmpty();
    assertThat(response.skipped())
        .containsExactly(
            new RepositoryFileContentResponse.SkippedFile("a.py", RemoteFiles.TIME_LIMIT),
            new RepositoryFileContentResponse.SkippedFile("b.py", RemoteFiles.TIME_LIMIT));
    verify(provider, never()).readFile(any(), anyString(), anyString(), anyString(), any());
  }
}
