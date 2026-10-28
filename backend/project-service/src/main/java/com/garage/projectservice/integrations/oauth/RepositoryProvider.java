package com.garage.projectservice.integrations.oauth;

import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import java.net.URI;

/** One source-control provider (GitHub, Bitbucket) behind the shared OAuth flow. */
public interface RepositoryProvider {

  /** Lower-case provider key, matching code_repositories.provider. */
  String name();

  URI authorizationUrl(String state);

  RepositoryCredential exchangeCode(String code);

  /** Returns a new credential, or the same one if the provider's tokens do not expire. */
  RepositoryCredential refresh(RepositoryCredential credential);

  RemoteRepository fetchRepository(RepositoryCredential credential, String owner, String repo);
}
