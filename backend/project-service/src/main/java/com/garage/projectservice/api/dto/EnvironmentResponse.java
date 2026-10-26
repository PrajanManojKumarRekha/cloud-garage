package com.garage.projectservice.api.dto;

import java.util.UUID;

public record EnvironmentResponse(
    UUID id, String name, String environmentType, String cloudProvider) {}
