package com.garage.projectservice.repositoryfiles.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;

import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import com.garage.projectservice.connectintegration.service.ProjectAccessGuard;
import com.garage.projectservice.createrepository.repository.ProjectRepositoryCrudRepository;
import com.garage.projectservice.integrations.credentials.CredentialRefresher;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;

/** The service has a second, test-only constructor; Spring must still know which one to use. */
class RepositoryFilesServiceWiringTest {

  @Test
  void springCreatesTheServiceFromItsCollaborators() {
    new ApplicationContextRunner()
        .withBean(ProjectAccessGuard.class, () -> mock(ProjectAccessGuard.class))
        .withBean(
            ProjectRepositoryCrudRepository.class,
            () -> mock(ProjectRepositoryCrudRepository.class))
        .withBean(
            ProjectIntegrationRepository.class, () -> mock(ProjectIntegrationRepository.class))
        .withBean(RepositoryProviders.class, () -> mock(RepositoryProviders.class))
        .withBean(CredentialRefresher.class, () -> mock(CredentialRefresher.class))
        .withBean(RepositoryFilesService.class)
        .run(
            context ->
                assertThat(context).hasNotFailed().hasSingleBean(RepositoryFilesService.class));
  }
}
