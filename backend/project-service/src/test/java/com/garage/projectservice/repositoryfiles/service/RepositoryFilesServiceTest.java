package com.garage.projectservice.repositoryfiles.service;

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

import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import com.garage.projectservice.connectintegration.service.ProjectAccessGuard;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.domain.model.CodeRepository;
import com.garage.projectservice.domain.model.ProjectIntegration;
import com.garage.projectservice.integrations.credentials.CredentialRefresher;
import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import com.garage.projectservice.integrations.files.RemoteFiles;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import com.garage.projectservice.repositoryfiles.dto.RepositoryFileContentResponse;
import com.garage.projectservice.repositoryfiles.dto.RepositoryFileListResponse;
import com.garage.projectservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.ProviderCommunicationException;
import com.garage.projectservice.shared.exceptions.RepositoryCredentialUnavailableException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import java.time.Duration;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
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
      new CodeRepository(projectId, "app", URL, "github", "develop");

  @Mock private ProjectAccessGuard projectAccess;
  @Mock private ProjectRepositoryCrudRepository repositories;
  @Mock private ProjectIntegrationRepository integrations;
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
        projectAccess, repositories, integrations, providers, credentialRefresher, budget);
  }

  private void givenRepositoryAndCredential() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
    givenIntegration("active");
    when(credentialRefresher.freshCredential(integrationId, provider)).thenReturn(credential);
  }

  private void givenIntegration(String status) {
    ProjectIntegration integration =
        new ProjectIntegration(projectId, "source_control", "github", null, status);
    ReflectionTestUtils.setField(integration, "integrationId", integrationId);
    when(integrations.findByProjectIdAndIntegrationTypeAndProvider(
            projectId, "source_control", "github"))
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
    doThrow(new ProjectNotFoundException(projectId))
        .when(projectAccess)
        .requireOwned(projectId, ownerId);

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(ProjectNotFoundException.class);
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
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
    when(integrations.findByProjectIdAndIntegrationTypeAndProvider(
            projectId, "source_control", "github"))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
    verifyNoInteractions(credentialRefresher);
  }

  @Test
  void reportsAnInactiveIntegrationAsCredentialUnavailable() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
    givenIntegration("inactive");

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
    verifyNoInteractions(credentialRefresher);
  }

  @Test
  void reportsAMissingStoredCredentialAsCredentialUnavailable() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
    givenIntegration("active");
    when(credentialRefresher.freshCredential(integrationId, provider))
        .thenThrow(new IntegrationNotFoundException());

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
  }

  @Test
  void asksForAReconnectWhenTheStoredConnectionCannotBeRenewed() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
    givenIntegration("active");
    when(credentialRefresher.freshCredential(integrationId, provider))
        .thenThrow(new InvalidRequestException("The connection has expired; reconnect"));

    assertThatThrownBy(() -> service.list(projectId, repositoryId, ownerId))
        .isInstanceOf(RepositoryCredentialUnavailableException.class)
        .hasMessageContaining("reconnect the repository");
  }

  @Test
  void passesARenewalOutageOnAsAProviderFailure() {
    when(repositories.findByRepositoryIdAndProjectId(repositoryId, projectId))
        .thenReturn(Optional.of(repository));
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
    givenIntegration("active");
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
    List<String> tooMany =
        java.util.stream.IntStream.rangeClosed(1, 21).mapToObj(i -> "f" + i).toList();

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
