package com.garage.repositoryintegrationservice.integrations.projects;

import java.util.UUID;

public record RepositoryMetadata(
    UUID repositoryId, String name, String repositoryUrl, String provider, String defaultBranch) {}
