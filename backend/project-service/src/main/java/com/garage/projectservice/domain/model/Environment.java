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
@Table(name = "environments")
public class Environment {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID environmentId;

  @Column(nullable = false)
  private UUID projectId;

  @Column(nullable = false)
  private String name;

  @Column(nullable = false)
  private String environmentType;

  private String cloudProvider;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private Instant updatedAt;

  protected Environment() {}

  public Environment(UUID projectId, String name, String environmentType, String cloudProvider) {
    this.projectId = projectId;
    this.name = name;
    this.environmentType = environmentType;
    this.cloudProvider = cloudProvider;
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

  public void update(String name, String environmentType, String cloudProvider) {
    this.name = name;
    this.environmentType = environmentType;
    this.cloudProvider = cloudProvider;
  }

  public UUID getEnvironmentId() {
    return environmentId;
  }

  public UUID getProjectId() {
    return projectId;
  }

  public String getName() {
    return name;
  }

  public String getEnvironmentType() {
    return environmentType;
  }

  public String getCloudProvider() {
    return cloudProvider;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
