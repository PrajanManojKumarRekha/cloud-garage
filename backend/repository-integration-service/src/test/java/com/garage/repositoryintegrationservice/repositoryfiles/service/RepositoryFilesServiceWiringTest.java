package com.garage.repositoryintegrationservice.repositoryfiles.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;

import com.garage.repositoryintegrationservice.integrations.credentials.CredentialRefresher;
import com.garage.repositoryintegrationservice.integrations.projects.ProjectAccessClient;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.persistence.repository.CodeRepositoryCrudRepository;
import com.garage.repositoryintegrationservice.persistence.repository.ProjectIntegrationCrudRepository;
import com.garage.repositoryintegrationservice.repositoryaccess.RepositoryAccess;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;

/** The service has a second, test-only constructor; Spring must still know which one to use. */
class RepositoryFilesServiceWiringTest {

  @Test
  void springCreatesTheServiceFromItsCollaborators() {
    new ApplicationContextRunner()
        .withBean(ProjectAccessClient.class, () -> mock(ProjectAccessClient.class))
        .withBean(
            CodeRepositoryCrudRepository.class, () -> mock(CodeRepositoryCrudRepository.class))
        .withBean(
            ProjectIntegrationCrudRepository.class,
            () -> mock(ProjectIntegrationCrudRepository.class))
        .withBean(RepositoryProviders.class, () -> mock(RepositoryProviders.class))
        .withBean(CredentialRefresher.class, () -> mock(CredentialRefresher.class))
        .withBean(RepositoryAccess.class)
        .withBean(RepositoryFilesService.class)
        .run(
            context ->
                assertThat(context).hasNotFailed().hasSingleBean(RepositoryFilesService.class));
  }
}
