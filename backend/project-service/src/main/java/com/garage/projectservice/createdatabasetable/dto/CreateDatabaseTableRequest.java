package com.garage.projectservice.createdatabasetable.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

public record CreateDatabaseTableRequest(
    @NotBlank @Size(max = 255) String tableName,
    @Size(max = 255) @Pattern(regexp = ".*\\S.*") String schemaName,
    @Pattern(regexp = ".*\\S.*") String description) {

  public CreateDatabaseTableRequest {
    tableName = trimOptional(tableName);
    schemaName = trimOptional(schemaName);
    description = trimOptional(description);
  }

  private static String trimOptional(String value) {
    return value == null ? null : value.trim();
  }
}
