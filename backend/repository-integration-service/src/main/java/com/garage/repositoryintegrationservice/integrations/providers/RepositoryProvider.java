package com.garage.repositoryintegrationservice.integrations.providers;

import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import java.net.URI;

/** One source-control provider (GitHub, Bitbucket) behind the shared OAuth flow. */
public interface RepositoryProvider {

  /** Lower-case provider key, such as "github" or "bitbucket". */
  String name();

  URI authorizationUrl(String state);

  RepositoryCredential exchangeCode(String code);

  /** Returns a new credential, or the same one if the provider's tokens do not expire. */
  RepositoryCredential refresh(RepositoryCredential credential);

  RemoteRepository fetchRepository(RepositoryCredential credential, String owner, String repo);

  /**
   * Lists the files on a branch (paths and sizes only), within `limits`. `repositoryUrl` is the
   * address stored on the linked repository.
   */
  RemoteFiles.Listing listFiles(
      RepositoryCredential credential,
      String repositoryUrl,
      String branch,
      RemoteFiles.Limits limits);

  /** Reads one file as text. A missing, oversized or binary file is reported, not thrown. */
  RemoteFiles.Content readFile(
      RepositoryCredential credential,
      String repositoryUrl,
      String branch,
      String path,
      RemoteFiles.Limits limits);
}
