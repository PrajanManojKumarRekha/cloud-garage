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
@Table(name = "project_components")
public class ProjectComponent {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID componentId;

  @Column(nullable = false)
  private UUID projectId;

  private UUID repositoryId;

  @Column(nullable = false)
  private String name;

  private String description;

  @Column(nullable = false)
  private String componentType;

  private String technology;

  private String sourcePath;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private Instant updatedAt;

  protected ProjectComponent() {}

  public ProjectComponent(
      UUID projectId,
      UUID repositoryId,
      String name,
      String description,
      String componentType,
      String technology,
      String sourcePath) {
    this.projectId = projectId;
    this.repositoryId = repositoryId;
    this.name = name;
    this.description = description;
    this.componentType = componentType;
    this.technology = technology;
    this.sourcePath = sourcePath;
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

  public void update(
      String name, String description, String componentType, String technology, String sourcePath) {
    this.name = name;
    this.description = description;
    this.componentType = componentType;
    this.technology = technology;
    this.sourcePath = sourcePath;
  }

  public void assignRepository(UUID repositoryId) {
    this.repositoryId = repositoryId;
  }

  public UUID getComponentId() {
    return componentId;
  }

  public UUID getProjectId() {
    return projectId;
  }

  public UUID getRepositoryId() {
    return repositoryId;
  }

  public String getName() {
    return name;
  }

  public String getDescription() {
    return description;
  }

  public String getComponentType() {
    return componentType;
  }

  public String getTechnology() {
    return technology;
  }

  public String getSourcePath() {
    return sourcePath;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
