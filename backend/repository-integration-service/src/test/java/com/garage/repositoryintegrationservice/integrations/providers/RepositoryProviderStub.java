package com.garage.repositoryintegrationservice.integrations.providers;

import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import java.io.OutputStream;

/** Test adapter for services that do not exercise repository file operations. */
public abstract class RepositoryProviderStub implements RepositoryProvider {

  @Override
  public RemoteFiles.Listing listFiles(
      RepositoryCredential credential,
      String repositoryUrl,
      String branch,
      RemoteFiles.Limits limits) {
    throw new UnsupportedOperationException();
  }

  @Override
  public RemoteFiles.Content readFile(
      RepositoryCredential credential,
      String repositoryUrl,
      String branch,
      String path,
      RemoteFiles.Limits limits) {
    throw new UnsupportedOperationException();
  }

  @Override
  public String resolveRef(RepositoryCredential credential, String repositoryUrl, String ref) {
    throw new UnsupportedOperationException();
  }

  @Override
  public void downloadArchive(
      RepositoryCredential credential,
      String repositoryUrl,
      String commitSha,
      RemoteFiles.ArchiveLimits limits,
      OutputStream out) {
    throw new UnsupportedOperationException();
  }
}
