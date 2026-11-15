package com.garage.repositoryintegrationservice.integrations.credentials;

import java.util.Optional;
import java.util.UUID;

/** Stores repository credentials outside the database, keyed by project integration. */
public interface CredentialStore {

  /** Creates or replaces the credential for this integration. */
  void save(UUID integrationId, RepositoryCredential credential);

  /** Returns the credential, or empty if none is stored. */
  Optional<RepositoryCredential> find(UUID integrationId);

  /** Removes the credential. Deleting a missing credential is not an error. */
  void delete(UUID integrationId);
}
