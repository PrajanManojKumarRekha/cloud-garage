package com.garage.repositoryintegrationservice.integrations.credentials;

import java.util.UUID;

/** The credential store could not complete a request. Never carries token values. */
public final class CredentialStoreException extends RuntimeException {

  public CredentialStoreException(String operation, UUID integrationId, Throwable cause) {
    super("Could not " + operation + " credential for integration " + integrationId, cause);
  }
}
