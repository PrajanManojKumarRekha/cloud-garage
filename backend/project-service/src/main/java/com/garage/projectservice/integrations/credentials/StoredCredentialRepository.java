package com.garage.projectservice.integrations.credentials;

import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Spring Data JPA repository for StoredCredential.
 *
 * <p>Spring automatically generates SQL queries from method signatures:
 *
 * <p>- save(credential) → INSERT or UPDATE
 * - findByIntegrationId(id) → SELECT WHERE integration_id = ?
 * - deleteById(id) → DELETE WHERE integration_id = ?
 *
 * <p>No need to write SQL; method names declare the intent, Spring writes the queries.
 */
@Repository
public interface StoredCredentialRepository extends JpaRepository<StoredCredential, UUID> {

  /**
   * Find a credential by its integration ID.
   *
   * @param integrationId the UUID of the integration (project's Bitbucket/GitHub connection)
   * @return Optional containing the credential if found, empty if not
   */
  Optional<StoredCredential> findByIntegrationId(UUID integrationId);
}
