package com.garage.repositoryintegrationservice.integrations.models;

/** Repository details as reported by the provider. */
public record RemoteRepository(String name, String url, String defaultBranch) {

  public RemoteRepository {
    if (defaultBranch == null || defaultBranch.isBlank()) {
      defaultBranch = "main";
    }
  }
}
