package com.garage.projectservice.domain.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.PreUpdate;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "projects")
public class Project {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID projectId;

  @Column(nullable = false)
  private UUID ownerUserId;

  @Column(nullable = false)
  private String name;

  private String description;

  @Enumerated(EnumType.STRING)
  @Column(nullable = false)
  private ArchitectureType architectureType;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private Instant updatedAt;

  private Instant deletedAt;

  protected Project() {}

  public Project(
      UUID ownerUserId, String name, String description, ArchitectureType architectureType) {
    this.ownerUserId = ownerUserId;
    this.name = name;
    this.description = description;
    this.architectureType = architectureType;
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

  public void update(String name, String description, ArchitectureType architectureType) {
    this.name = name;
    this.description = description;
    this.architectureType = architectureType;
  }

  public void markDeleted() {
    this.deletedAt = Instant.now();
  }

  public UUID getProjectId() {
    return projectId;
  }

  public UUID getOwnerUserId() {
    return ownerUserId;
  }

  public String getName() {
    return name;
  }

  public String getDescription() {
    return description;
  }

  public ArchitectureType getArchitectureType() {
    return architectureType;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }

  public Instant getDeletedAt() {
    return deletedAt;
  }
}
