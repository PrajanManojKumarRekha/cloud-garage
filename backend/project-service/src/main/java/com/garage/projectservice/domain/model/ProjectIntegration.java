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
@Table(name = "project_integrations")
public class ProjectIntegration {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID integrationId;

  @Column(nullable = false)
  private UUID projectId;

  @Column(nullable = false)
  private String integrationType;

  @Column(nullable = false)
  private String provider;

  private String externalResourceId;

  @Column(nullable = false)
  private String status;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private Instant updatedAt;

  protected ProjectIntegration() {}

  public ProjectIntegration(
      UUID projectId,
      String integrationType,
      String provider,
      String externalResourceId,
      String status) {
    this.projectId = projectId;
    this.integrationType = integrationType;
    this.provider = provider;
    this.externalResourceId = externalResourceId;
    this.status = status;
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

  public void updateStatus(String status) {
    this.status = status;
  }

  public UUID getIntegrationId() {
    return integrationId;
  }

  public UUID getProjectId() {
    return projectId;
  }

  public String getIntegrationType() {
    return integrationType;
  }

  public String getProvider() {
    return provider;
  }

  public String getExternalResourceId() {
    return externalResourceId;
  }

  public String getStatus() {
    return status;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
