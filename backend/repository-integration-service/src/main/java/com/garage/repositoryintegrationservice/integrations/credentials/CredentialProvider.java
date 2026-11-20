package com.garage.repositoryintegrationservice.integrations.credentials;

import com.garage.repositoryintegrationservice.integrations.providers.RepositoryProvider;
import java.util.UUID;

public interface CredentialProvider {

  RepositoryCredential freshCredential(UUID integrationId, RepositoryProvider provider);
}
