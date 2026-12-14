package com.garage.repositoryintegrationservice.integrations.projects;

import com.garage.repositoryintegrationservice.config.InternalAccessInterceptor;
import com.garage.repositoryintegrationservice.config.InternalAccessProperties;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import java.net.URI;
import java.time.Duration;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.util.UriComponentsBuilder;

/**
 * Asks Project Service whether a user owns a project, through its internal can-access endpoint.
 * Every feature that acts on a project (file reads here, the OAuth flow in SCRUM-139) checks
 * ownership through this class first.
 */
@Component
public class ProjectAccessClient {

  private static final Logger log = LoggerFactory.getLogger(ProjectAccessClient.class);

  // Short on purpose: this check runs before a file read's 20-second provider budget, and the
  // Diagnosis Service gives the whole call 25 seconds. No retry, for the same reason.
  private static final Duration CONNECT_TIMEOUT = Duration.ofSeconds(2);
  private static final Duration READ_TIMEOUT = Duration.ofSeconds(3);

  private final URI baseUri;
  private final String secret;
  private final RestClient http;

  @Autowired
  public ProjectAccessClient(
      ProjectServiceProperties projectService, InternalAccessProperties internalAccess) {
    this(projectService.uri(), internalAccess.secret(), defaultHttpClient());
  }

  ProjectAccessClient(URI baseUri, String secret, RestClient http) {
    this.baseUri = baseUri;
    this.secret = secret == null || secret.isBlank() ? null : secret;
    this.http = http;
  }

  /**
   * Returns normally if the user owns the project.
   *
   * @throws ProjectNotFoundException if the project is missing, deleted or someone else's
   * @throws ProjectServiceUnavailableException if Project Service cannot give an answer
   */
  public void requireOwned(UUID projectId, UUID userId) {
    if (!canAccess(projectId, userId)) {
      throw new ProjectNotFoundException();
    }
  }

  private boolean canAccess(UUID projectId, UUID userId) {
    if (secret == null) {
      throw new ProjectServiceUnavailableException(
          "Ownership cannot be checked: no internal secret is configured", null);
    }
    URI uri =
        UriComponentsBuilder.fromUri(baseUri)
            .pathSegment("internal", "v1", "projects", projectId.toString(), "can-access")
            .queryParam("userId", userId)
            .build()
            .encode()
            .toUri();
    CanAccessResponse body;
    try {
      body =
          http.get()
              .uri(uri)
              .header(InternalAccessInterceptor.HEADER, secret)
              .accept(MediaType.APPLICATION_JSON)
              .retrieve()
              .body(CanAccessResponse.class);
    } catch (RestClientResponseException exception) {
      int status = exception.getStatusCode().value();
      if (status == 401) {
        // The two services have different INTERNAL_API_SECRET values: a config fix, not an outage.
        log.warn("Project Service rejected this service's internal secret");
      }
      throw new ProjectServiceUnavailableException(
          "Project Service answered the ownership check with status " + status, null);
    } catch (RestClientException exception) {
      throw new ProjectServiceUnavailableException(
          "Project Service could not be reached for the ownership check", exception);
    }
    if (body == null || body.canAccess() == null) {
      throw new ProjectServiceUnavailableException(
          "Project Service gave no ownership answer", null);
    }
    return body.canAccess();
  }

  private static RestClient defaultHttpClient() {
    SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
    factory.setConnectTimeout(CONNECT_TIMEOUT);
    factory.setReadTimeout(READ_TIMEOUT);
    return RestClient.builder().requestFactory(factory).build();
  }

  /** Project Service's answer: {@code {"canAccess": true|false}}. */
  record CanAccessResponse(Boolean canAccess) {}
}
