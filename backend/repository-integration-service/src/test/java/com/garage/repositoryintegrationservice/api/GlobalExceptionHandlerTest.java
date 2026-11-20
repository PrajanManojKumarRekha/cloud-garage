package com.garage.repositoryintegrationservice.api;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.repositoryintegrationservice.integrations.credentials.CredentialStoreException;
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
