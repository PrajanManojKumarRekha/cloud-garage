package com.garage.repositoryintegrationservice.api;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.repositoryintegrationservice.integrations.credentials.CredentialStoreException;
import com.garage.repositoryintegrationservice.shared.exceptions.ArchiveTooLargeException;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.RefNotFoundException;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;

/**
 * Mappings that no controller test can trigger without breaking the layering rule (controllers, and
 * their tests, must not touch integration classes).
 */
class GlobalExceptionHandlerTest {

  private final GlobalExceptionHandler handler = new GlobalExceptionHandler();

  @Test
  void mapsInvalidRequestsToBadRequest() {
    ResponseEntity<ProblemDetail> response =
        handler.handleInvalidRequest(new InvalidRequestException("Invalid or expired state"));

    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.BAD_REQUEST);
    assertThat(response.getBody()).isNotNull();
    assertThat(response.getBody().getTitle()).isEqualTo("Invalid request");
  }

  @Test
  void mapsAMissingRefToNotFound() {
    ResponseEntity<ProblemDetail> response = handler.handleRefNotFound(new RefNotFoundException());

    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND);
    assertThat(response.getBody()).isNotNull();
    assertThat(response.getBody().getTitle()).isEqualTo("Ref not found");
  }

  @Test
  void mapsATooLargeArchiveToPayloadTooLarge() {
    ResponseEntity<ProblemDetail> response =
        handler.handleArchiveTooLarge(new ArchiveTooLargeException(1024));

    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.PAYLOAD_TOO_LARGE);
    assertThat(response.getBody()).isNotNull();
    assertThat(response.getBody().getTitle()).isEqualTo("Archive too large");
  }

  @Test
  void hidesInaccessibleProjectsBehindNotFound() {
    ResponseEntity<ProblemDetail> response =
        handler.handleProjectNotFound(new ProjectNotFoundException());

    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND);
  }

  @Test
  void mapsMissingIntegrationsToNotFound() {
    ResponseEntity<ProblemDetail> response =
        handler.handleIntegrationNotFound(new IntegrationNotFoundException());

    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND);
  }

  @Test
  void doesNotExposeProjectServiceFailureDetails() {
    ResponseEntity<ProblemDetail> response =
        handler.handleProjectServiceUnavailable(
            new ProjectServiceUnavailableException(
                "Project Service could not verify project access",
                new RuntimeException("secret detail")));

    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.SERVICE_UNAVAILABLE);
    assertThat(response.getBody()).isNotNull();
    assertThat(response.getBody().getDetail()).doesNotContain("secret detail");
  }

  @Test
  void answers503WithoutDetailsWhenStoredCredentialsCannotBeRead() {
    UUID integrationId = UUID.randomUUID();

    ResponseEntity<ProblemDetail> response =
        handler.handleCredentialStoreFailure(
            new CredentialStoreException("read", integrationId, null));

    assertThat(response.getStatusCode()).isEqualTo(HttpStatus.SERVICE_UNAVAILABLE);
    assertThat(response.getBody().getTitle()).isEqualTo("Credential store unavailable");
    assertThat(response.getBody().getDetail()).doesNotContain(integrationId.toString());
  }
}
