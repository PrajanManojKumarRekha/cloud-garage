package com.garage.projectservice.api.dto;

import com.garage.projectservice.domain.model.Environment;
import java.util.UUID;

public record EnvironmentResponse(
    UUID id, String name, String environmentType, String cloudProvider) {

  public static EnvironmentResponse from(Environment environment) {
    return new EnvironmentResponse(
        environment.getEnvironmentId(),
        environment.getName(),
        environment.getEnvironmentType(),
        environment.getCloudProvider());
  }
}
