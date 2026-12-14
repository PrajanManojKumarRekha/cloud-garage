package com.garage.projectservice.api.dto;

import com.garage.projectservice.domain.model.DatabaseTable;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

public record DatabaseTableResponse(
    UUID id,
    UUID databaseComponentId,
    String tableName,
    String schemaName,
    String description,
    List<DatabaseColumnResponse> columns,
    List<DatabaseForeignKeyResponse> foreignKeys,
    List<DatabaseIndexResponse> indexes,
    Instant createdAt,
    Instant updatedAt) {

  public static DatabaseTableResponse from(DatabaseTable table) {
    return new DatabaseTableResponse(
        table.getDatabaseTableId(),
        table.getDatabaseComponentId(),
        table.getTableName(),
        table.getSchemaName(),
        table.getDescription(),
        table.getColumns().stream()
            .map(
                column ->
                    new DatabaseColumnResponse(
                        column.name(), column.dataType(), column.nullable(), column.primaryKey()))
            .toList(),
        table.getForeignKeys().stream()
            .map(
                key ->
                    new DatabaseForeignKeyResponse(
                        key.name(),
                        key.columns(),
                        key.referencedSchema(),
                        key.referencedTable(),
                        key.referencedColumns()))
            .toList(),
        List.of(),
        table.getCreatedAt(),
        table.getUpdatedAt());
  }
}
