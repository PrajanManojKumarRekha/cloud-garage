package com.garage.projectservice.domain.model;

import java.util.List;

public record DatabaseForeignKey(
    String name,
    List<String> columns,
    String referencedSchema,
    String referencedTable,
    List<String> referencedColumns) {}
