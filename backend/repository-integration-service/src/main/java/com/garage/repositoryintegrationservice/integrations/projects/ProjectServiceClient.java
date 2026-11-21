package com.garage.repositoryintegrationservice.integrations.projects;

import com.garage.repositoryintegrationservice.config.InternalAccessProperties;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

/** Calls Project Service instead of reading the database owned by that service. */
@Component
public class ProjectServiceClient implements ProjectAccessChecker, ProjectMetadataStore {

  static final String INTERNAL_SECRET_HEADER = "X-Internal-Secret";

  private final RestClient http;
  private final String internalSecret;

  @Autowired
  public ProjectServiceClient(
      ProjectServiceProperties properties, InternalAccessProperties internalAccess) {
    this(
        RestClient.builder().baseUrl(properties.uri().toString()).build(), internalAccess.secret());
  }

  ProjectServiceClient(RestClient http, String internalSecret) {
    this.http = http;
    this.internalSecret = internalSecret;
  }

  @Override
  public boolean canAccess(UUID projectId, UUID userId) {
    try {
      ProjectAccessResponse response =
          http.get()
              .uri(
                  uriBuilder ->
                      uriBuilder
                          .path("/internal/v1/projects/{projectId}/can-access")
                          .queryParam("userId", userId)
                          .build(projectId))
              .header(INTERNAL_SECRET_HEADER, internalSecret)
              .retrieve()
              .body(ProjectAccessResponse.class);
      return response != null && response.canAccess();
    } catch (RestClientException exception) {
      throw new ProjectServiceUnavailableException(
          "Project Service could not answer the access check", exception);
    }
  }

  @Override
  public void saveRepository(UUID projectId, RepositoryMetadata repository) {
    try {
      http.put()
          .uri(
              "/internal/v1/projects/{projectId}/repositories/{repositoryId}",
              projectId,
              repository.repositoryId())
          .header(INTERNAL_SECRET_HEADER, internalSecret)
          .body(repository)
          .retrieve()
          .toBodilessEntity();
    } catch (RestClientException exception) {
      throw new ProjectServiceUnavailableException(
          "Project Service could not store repository metadata", exception);
    }
  }
}
