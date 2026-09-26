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
@Table(name = "component_relationships")
public class ComponentRelationship {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID relationshipId;

  @Column(nullable = false)
  private UUID projectId;

  @Column(nullable = false)
  private UUID sourceComponentId;

  @Column(nullable = false)
  private UUID targetComponentId;

  @Column(nullable = false)
  private String relationshipType;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private Instant updatedAt;

  protected ComponentRelationship() {}

  public ComponentRelationship(
      UUID projectId, UUID sourceComponentId, UUID targetComponentId, String relationshipType) {
    this.projectId = projectId;
    this.sourceComponentId = sourceComponentId;
    this.targetComponentId = targetComponentId;
    this.relationshipType = relationshipType;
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

  public UUID getRelationshipId() {
    return relationshipId;
  }

  public UUID getProjectId() {
    return projectId;
  }

  public UUID getSourceComponentId() {
    return sourceComponentId;
  }

  public UUID getTargetComponentId() {
    return targetComponentId;
  }

  public String getRelationshipType() {
    return relationshipType;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
