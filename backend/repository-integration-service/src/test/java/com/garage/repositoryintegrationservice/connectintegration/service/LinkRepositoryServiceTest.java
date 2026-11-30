package com.garage.repositoryintegrationservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.repositoryintegrationservice.api.dto.LinkedRepositoryResponse;
import com.garage.repositoryintegrationservice.connectintegration.dto.LinkRepositoryRequest;
import com.garage.repositoryintegrationservice.connectintegration.repository.ProjectIntegrationStore;
import com.garage.repositoryintegrationservice.connectintegration.repository.RepositoryLinkStore;
import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.domain.model.SourceControlProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialProvider;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviderStub;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.RefNotFoundException;
import java.net.URI;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class LinkRepositoryServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID USER_ID = UUID.randomUUID();

  @Test
  void fetchesAndSavesTheRepository() {
    ProjectIntegration integration =
        new ProjectIntegration(PROJECT_ID, SourceControlProvider.GITHUB);
    FixedIntegrations integrations = new FixedIntegrations(integration);
    CapturingRepositories repositories = new CapturingRepositories();
    CredentialProvider credentials =
        (integrationId, provider) -> new RepositoryCredential("github", "access-token", null, null);
    LinkRepositoryService service = service(integrations, credentials, repositories);

    LinkedRepositoryResponse response =
        service.link(
            PROJECT_ID, USER_ID, "github", new LinkRepositoryRequest("example/cloud-garage"));

    assertThat(response.name()).isEqualTo("cloud-garage");
    assertThat(response.url()).isEqualTo("https://github.com/example/cloud-garage");
    assertThat(repositories.saved.getProvider()).isEqualTo(SourceControlProvider.GITHUB);
    assertThat(repositories.saved.getDefaultBranch()).isEqualTo("main");
  }

  @Test
  void linksTheBranchTheUserChose() {
    ProjectIntegration integration =
        new ProjectIntegration(PROJECT_ID, SourceControlProvider.GITHUB);
    CapturingRepositories repositories = new CapturingRepositories();
    LinkRepositoryService service =
        service(
            new FixedIntegrations(integration),
            (id, provider) -> new RepositoryCredential("github", "access-token", null, null),
            repositories);

    LinkedRepositoryResponse response =
        service.link(
            PROJECT_ID,
            USER_ID,
            "github",
            new LinkRepositoryRequest("example/cloud-garage", "develop"));

    assertThat(repositories.saved.getDefaultBranch()).isEqualTo("develop");
    assertThat(response.defaultBranch()).isEqualTo("develop");
  }

  @Test
  void refusesABranchTheRepositoryDoesNotHave() {
    ProjectIntegration integration =
        new ProjectIntegration(PROJECT_ID, SourceControlProvider.GITHUB);
    CapturingRepositories repositories = new CapturingRepositories();

    assertThatThrownBy(
            () ->
                service(
                        new FixedIntegrations(integration),
                        (id, provider) -> new RepositoryCredential("github", "t", null, null),
                        repositories)
                    .link(
                        PROJECT_ID,
                        USER_ID,
                        "github",
                        new LinkRepositoryRequest("example/cloud-garage", "no-such-branch")))
        .isInstanceOf(RefNotFoundException.class);
    assertThat(repositories.saved).isNull();
  }

  @Test
  void requiresAnActiveIntegration() {
    ProjectIntegration inactive = new ProjectIntegration(PROJECT_ID, SourceControlProvider.GITHUB);
    inactive.deactivate();

    assertThatThrownBy(
            () ->
                service(
                        new FixedIntegrations(inactive),
                        (id, provider) -> null,
                        new CapturingRepositories())
                    .link(
                        PROJECT_ID,
                        USER_ID,
                        "github",
                        new LinkRepositoryRequest("example/cloud-garage")))
        .isInstanceOf(IntegrationNotFoundException.class);
  }

  private static LinkRepositoryService service(
      ProjectIntegrationStore integrations,
      CredentialProvider credentials,
      RepositoryLinkStore repositories) {
    return new LinkRepositoryService(
        new ProjectAccessGuard((project, user) -> true),
        new RepositoryProviders(List.of(new StubProvider())),
        integrations,
        credentials,
        repositories);
  }

  private static final class FixedIntegrations implements ProjectIntegrationStore {
    private final ProjectIntegration value;

    private FixedIntegrations(ProjectIntegration value) {
      this.value = value;
    }

    @Override
    public Optional<ProjectIntegration> findByProjectIdAndProvider(
        UUID projectId, SourceControlProvider provider) {
      return Optional.ofNullable(value);
    }

    @Override
    public List<ProjectIntegration> findByProjectId(UUID projectId) {
      return List.of(value);
    }

    @Override
    public ProjectIntegration save(ProjectIntegration integration) {
      return integration;
    }
  }

  private static final class CapturingRepositories implements RepositoryLinkStore {
    private CodeRepository saved;

    @Override
    public Optional<CodeRepository> findFirstByProjectIdAndProvider(
        UUID projectId, SourceControlProvider provider) {
      return Optional.ofNullable(saved);
    }

    @Override
    public CodeRepository save(CodeRepository repository) {
      saved = repository;
      return repository;
    }
  }

  private static final class StubProvider extends RepositoryProviderStub {
    @Override
    public String name() {
      return "github";
    }

    @Override
    public URI authorizationUrl(String state) {
      throw new UnsupportedOperationException();
    }

    @Override
    public RepositoryCredential exchangeCode(String code) {
      throw new UnsupportedOperationException();
    }

    @Override
    public RepositoryCredential refresh(RepositoryCredential credential) {
      return credential;
    }

    @Override
    public RemoteRepository fetchRepository(
        RepositoryCredential credential, String owner, String repo) {
      return new RemoteRepository(repo, "https://github.com/" + owner + "/" + repo, "main");
    }

    @Override
    public String resolveRef(RepositoryCredential credential, String repositoryUrl, String ref) {
      if (ref.equals("main") || ref.equals("develop")) {
        return "0123456789abcdef0123456789abcdef01234567";
      }
      throw new RefNotFoundException();
    }
  }
}
