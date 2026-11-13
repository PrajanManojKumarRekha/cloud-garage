package com.garage.projectservice.createdatabasetable.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.List;

public record CreateDatabaseTableRequest(
    @NotBlank @Size(max = 255) String tableName,
    @Size(max = 255) @Pattern(regexp = ".*\\S.*") String schemaName,
    @Pattern(regexp = ".*\\S.*") String description,
    @NotEmpty @Size(max = 200) List<@Valid DatabaseColumnRequest> columns,
    @Size(max = 100) List<@Valid DatabaseForeignKeyRequest> foreignKeys) {

  public CreateDatabaseTableRequest(String tableName, String schemaName, String description) {
    this(tableName, schemaName, description, List.of(), List.of());
  }

  public CreateDatabaseTableRequest {
    tableName = trimOptional(tableName);
    schemaName = trimOptional(schemaName);
    description = trimOptional(description);
    columns = columns == null ? List.of() : List.copyOf(columns);
    foreignKeys = foreignKeys == null ? List.of() : List.copyOf(foreignKeys);
  }

  private static String trimOptional(String value) {
    return value == null ? null : value.trim();
  }

  public record DatabaseColumnRequest(
      @NotBlank @Size(max = 255) String name,
      @NotBlank @Size(max = 255) String dataType,
      boolean nullable,
      boolean primaryKey) {}

  public record DatabaseForeignKeyRequest(
      @Size(max = 255) String name,
      @NotEmpty List<@NotBlank @Size(max = 255) String> columns,
      @Size(max = 255) String referencedSchema,
      @NotBlank @Size(max = 255) String referencedTable,
      @NotEmpty List<@NotBlank @Size(max = 255) String> referencedColumns) {}
}
