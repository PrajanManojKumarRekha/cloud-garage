package com.garage.projectservice.api.dto;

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
    Instant updatedAt) {}
