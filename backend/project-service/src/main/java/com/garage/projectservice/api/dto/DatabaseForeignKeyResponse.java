package com.garage.projectservice.api.dto;

import java.util.List;

public record DatabaseForeignKeyResponse(
    String name,
    List<String> columns,
    String referencedSchema,
    String referencedTable,
    List<String> referencedColumns) {
  // No additional record members.
}
