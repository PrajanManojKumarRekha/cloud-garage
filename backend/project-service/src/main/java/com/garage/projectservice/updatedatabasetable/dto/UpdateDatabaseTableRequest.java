package com.garage.projectservice.updatedatabasetable.dto;

import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import tools.jackson.databind.annotation.JsonDeserialize;

@JsonDeserialize
public final class UpdateDatabaseTableRequest {

  private String tableName;
  private String schemaName;
  private String description;
  private boolean tableNamePresent;
  private boolean schemaNamePresent;
  private boolean descriptionPresent;

  @NotBlank
  @Size(max = 255)
  public String getTableName() {
    return tableName;
  }

  public void setTableName(String tableName) {
    tableNamePresent = true;
    this.tableName = trim(tableName);
  }

  @Size(max = 255)
  @Pattern(regexp = ".*\\S.*")
  public String getSchemaName() {
    return schemaName;
  }

  public void setSchemaName(String schemaName) {
    schemaNamePresent = true;
    this.schemaName = trim(schemaName);
  }

  @Pattern(regexp = ".*\\S.*")
  public String getDescription() {
    return description;
  }

  public void setDescription(String description) {
    descriptionPresent = true;
    this.description = trim(description);
  }

  public boolean isTableNamePresent() {
    return tableNamePresent;
  }

  public boolean isSchemaNamePresent() {
    return schemaNamePresent;
  }

  public boolean isDescriptionPresent() {
    return descriptionPresent;
  }

  @AssertTrue(message = "at least one field must be supplied")
  public boolean isAnyFieldPresent() {
    return tableNamePresent || schemaNamePresent || descriptionPresent;
  }

  @AssertTrue(message = "supplied fields must not be null")
  public boolean isSuppliedValuesValid() {
    return (!tableNamePresent || tableName != null)
        && (!schemaNamePresent || schemaName != null)
        && (!descriptionPresent || description != null);
  }

  private static String trim(String value) {
    return value == null ? null : value.trim();
  }
}
