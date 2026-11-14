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
 * A provider repository linked to a project. Project Service components refer to it by {@code
 * repositoryId}, so relinking updates this row instead of replacing it.
 */
@Entity
@Table(name = "code_repositories")
public class CodeRepository {

  @Id
  @GeneratedValue(strategy = GenerationType.UUID)
  private UUID repositoryId;

  @Column(nullable = false, updatable = false)
  private UUID projectId;

  @Enumerated(EnumType.STRING)
  @Column(nullable = false, updatable = false)
  private SourceControlProvider provider;

  @Column(nullable = false)
  private String name;

  @Column(nullable = false)
  private String repositoryUrl;

  @Column(nullable = false)
  private String defaultBranch;

  @Column(nullable = false, updatable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private Instant updatedAt;

  protected CodeRepository() {}

  public CodeRepository(
      UUID projectId,
      SourceControlProvider provider,
      String name,
      String repositoryUrl,
      String defaultBranch) {
    this.projectId = projectId;
    this.provider = provider;
    this.name = name;
    this.repositoryUrl = repositoryUrl;
    this.defaultBranch = defaultBranch;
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

  public void update(String name, String repositoryUrl, String defaultBranch) {
    this.name = name;
    this.repositoryUrl = repositoryUrl;
    this.defaultBranch = defaultBranch;
  }

  public UUID getRepositoryId() {
    return repositoryId;
  }

  public UUID getProjectId() {
    return projectId;
  }

  public SourceControlProvider getProvider() {
    return provider;
  }

  public String getName() {
    return name;
  }

  public String getRepositoryUrl() {
    return repositoryUrl;
  }

  public String getDefaultBranch() {
    return defaultBranch;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public Instant getUpdatedAt() {
    return updatedAt;
  }
}
