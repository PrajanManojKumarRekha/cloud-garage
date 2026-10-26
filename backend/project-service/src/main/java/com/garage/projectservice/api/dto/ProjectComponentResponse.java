package com.garage.projectservice.api.dto;

import java.util.UUID;

public record ProjectComponentResponse(
    UUID id,
    UUID repositoryId,
    String name,
    String componentType,
    String description,
    String technology,
    String sourcePath) {}
