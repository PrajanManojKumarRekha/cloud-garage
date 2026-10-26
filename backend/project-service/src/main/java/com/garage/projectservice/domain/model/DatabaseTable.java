package com.garage.projectservice.domain.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.PreUpdate;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "database_tables")
public class DatabaseTable {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID databaseTableId;

  @Column(nullable = false)
  private UUID databaseComponentId;

  @Column(nullable = false)
  private String tableName;

  private String schemaName;

  private String description;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private Instant updatedAt;

  protected DatabaseTable() {}

  public DatabaseTable(
      UUID databaseComponentId, String tableName, String schemaName, String description) {
    this.databaseComponentId = databaseComponentId;
    this.tableName = tableName;
    this.schemaName = schemaName;
    this.description = description;
  }

  @PrePersist
  void onCreate() {
    createdAt = Instant.now();
    updatedAt = createdAt;
  }

  @PreUpdate
  void onUpdate() {
    updatedAt = Instant.now();
  }

  public void update(String tableName, String schemaName, String description) {
    this.tableName = tableName;
    this.schemaName = schemaName;
    this.description = description;
  }

  public UUID getDatabaseTableId() {
    return databaseTableId;
  }

  public UUID getDatabaseComponentId() {
    return databaseComponentId;
  }

  public String getTableName() {
    return tableName;
  }

  public String getSchemaName() {
    return schemaName;
  }

  public String getDescription() {
    return description;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
