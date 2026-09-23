package com.garage.projectservice.domain.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;

/**
 * Records which environment(s) a component is actually deployed into. Not populated by any feature
 * yet — reserved for the Diagnosis Service.
 */
@Entity
@Table(name = "component_environments")
public class ComponentEnvironment {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID componentEnvironmentId;

  @Column(nullable = false)
  private UUID componentId;

  @Column(nullable = false)
  private UUID environmentId;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  protected ComponentEnvironment() {}

  public ComponentEnvironment(UUID componentId, UUID environmentId) {
    this.componentId = componentId;
    this.environmentId = environmentId;
  }

  @PrePersist
  void onCreate() {
    createdAt = Instant.now();
  }

  public UUID getComponentEnvironmentId() {
    return componentEnvironmentId;
  }

  public UUID getComponentId() {
    return componentId;
  }

  public UUID getEnvironmentId() {
    return environmentId;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }
}
