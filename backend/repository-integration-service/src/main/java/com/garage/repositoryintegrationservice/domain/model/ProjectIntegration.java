package com.garage.repositoryintegrationservice.domain.model;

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

/**
 * A project's connection to one provider. Its id keys the stored OAuth credential, so the row is
 * deactivated on disconnect and reactivated on reconnect rather than deleted.
 */
@Entity
@Table(name = "project_integrations")
public class ProjectIntegration {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID integrationId;

  @Column(nullable = false, updatable = false)
  private UUID projectId;

  @Enumerated(EnumType.STRING)
  @Column(nullable = false, updatable = false)
  private SourceControlProvider provider;

  @Enumerated(EnumType.STRING)
  @Column(nullable = false)
  private IntegrationStatus status;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private Instant updatedAt;

  protected ProjectIntegration() {}

  public ProjectIntegration(UUID projectId, SourceControlProvider provider) {
    this.projectId = projectId;
    this.provider = provider;
    this.status = IntegrationStatus.ACTIVE;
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

  public void activate() {
    status = IntegrationStatus.ACTIVE;
  }

  public void deactivate() {
    status = IntegrationStatus.INACTIVE;
  }

  public boolean isActive() {
    return status == IntegrationStatus.ACTIVE;
  }

  public UUID getIntegrationId() {
    return integrationId;
  }

  public UUID getProjectId() {
    return projectId;
  }

  public SourceControlProvider getProvider() {
    return provider;
  }

  public IntegrationStatus getStatus() {
    return status;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
