package com.garage.repositoryintegrationservice.repositoryaccess;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import com.garage.repositoryintegrationservice.domain.model.ProjectIntegration;
import com.garage.repositoryintegrationservice.integrations.credentials.CredentialRefresher;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.projects.ProjectAccessClient;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProviders;
import com.garage.repositoryintegrationservice.persistence.repository.CodeRepositoryCrudRepository;
import com.garage.repositoryintegrationservice.persistence.repository.ProjectIntegrationCrudRepository;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryNotFoundException;
import java.util.UUID;
import org.springframework.stereotype.Component;

/**
 * The one place that decides whether a user may read a linked repository and with which credential.
 * Reading files and downloading archives both go through it, so ownership and token refresh are
 * never implemented twice.
 *
 * <p>Not transactional on purpose: the ownership check and token refresh are network calls and must
 * not hold a database connection.
 */
@Component
public class RepositoryAccess {

  private final ProjectAccessClient projectAccess;
  private final CodeRepositoryCrudRepository repositories;
  private final ProjectIntegrationCrudRepository integrations;
  private final RepositoryProviders providers;
  private final CredentialRefresher credentialRefresher;

  public RepositoryAccess(
      ProjectAccessClient projectAccess,
      CodeRepositoryCrudRepository repositories,
      ProjectIntegrationCrudRepository integrations,
      RepositoryProviders providers,
      CredentialRefresher credentialRefresher) {
    this.projectAccess = projectAccess;
    this.repositories = repositories;
    this.integrations = integrations;
    this.providers = providers;
    this.credentialRefresher = credentialRefresher;
  }

  /** Checks ownership first, then finds the repository and a usable credential for its provider. */
  public Access open(UUID projectId, UUID repositoryId, UUID ownerUserId) {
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

  /** A repository the user may read, with its provider and a fresh credential. */
  public record Access(
      CodeRepository repository, RepositoryProvider provider, RepositoryCredential credential) {}
}
