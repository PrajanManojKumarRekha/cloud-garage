package com.garage.repositoryintegrationservice.api;

import com.garage.repositoryintegrationservice.integrations.credentials.CredentialStoreException;
import com.garage.repositoryintegrationservice.shared.exceptions.ArchiveTooLargeException;
import com.garage.repositoryintegrationservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.InternalAccessException;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProjectServiceUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RefNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryNotFoundException;
import java.net.URI;
import java.util.LinkedHashMap;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.FieldError;
import org.springframework.web.ErrorResponse;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingRequestHeaderException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

/**
 * Turns exceptions into RFC 9457 problem responses in the same shape as Project Service, so other
 * Garage services can read errors from either one the same way. The Diagnosis Service picks its
 * file-read and archive error kind from these statuses: 404 not found (a missing repository or
 * ref), 409 reconnect needed, 413 archive too large, 502 provider failed, 503 unavailable, 401 not
 * configured.
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

  private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

  @ExceptionHandler(ProjectNotFoundException.class)
  ResponseEntity<ProblemDetail> handleProjectNotFound(ProjectNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Project not found", exception.getMessage());
  }

  @ExceptionHandler(IntegrationNotFoundException.class)
  ResponseEntity<ProblemDetail> handleIntegrationNotFound(IntegrationNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Integration not found", exception.getMessage());
  }

  @ExceptionHandler(RepositoryNotFoundException.class)
  ResponseEntity<ProblemDetail> handleRepositoryNotFound(RepositoryNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Repository not found", exception.getMessage());
  }

  @ExceptionHandler(RefNotFoundException.class)
  ResponseEntity<ProblemDetail> handleRefNotFound(RefNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Ref not found", exception.getMessage());
  }

  @ExceptionHandler(ArchiveTooLargeException.class)
  ResponseEntity<ProblemDetail> handleArchiveTooLarge(ArchiveTooLargeException exception) {
    return response(HttpStatus.PAYLOAD_TOO_LARGE, "Archive too large", exception.getMessage());
  }

  @ExceptionHandler(InvalidRequestException.class)
  ResponseEntity<ProblemDetail> handleInvalidRequest(InvalidRequestException exception) {
    return response(HttpStatus.BAD_REQUEST, "Invalid request", exception.getMessage());
  }

  @ExceptionHandler(RepositoryCredentialUnavailableException.class)
  ResponseEntity<ProblemDetail> handleCredentialUnavailable(
      RepositoryCredentialUnavailableException exception) {
    return response(
        HttpStatus.CONFLICT, "Repository credential unavailable", exception.getMessage());
  }

  @ExceptionHandler(ProviderCommunicationException.class)
  ResponseEntity<ProblemDetail> handleProviderFailure(ProviderCommunicationException exception) {
    log.warn("Repository provider call failed: {}", exception.getMessage());
    return response(
        HttpStatus.BAD_GATEWAY,
        "Provider unavailable",
        "The repository provider could not be reached");
  }

  @ExceptionHandler(ProjectServiceUnavailableException.class)
  ResponseEntity<ProblemDetail> handleProjectServiceUnavailable(
      ProjectServiceUnavailableException exception) {
    log.warn("Project ownership could not be checked: {}", exception.getMessage());
    return response(
        HttpStatus.SERVICE_UNAVAILABLE,
        "Project Service unavailable",
        "Project ownership could not be checked");
  }

  @ExceptionHandler(CredentialStoreException.class)
  ResponseEntity<ProblemDetail> handleCredentialStoreFailure(CredentialStoreException exception) {
    log.error("Credential store call failed", exception);
    return response(
        HttpStatus.SERVICE_UNAVAILABLE,
        "Credential store unavailable",
        "Stored repository credentials could not be read");
  }

  @ExceptionHandler(MethodArgumentNotValidException.class)
  ResponseEntity<ProblemDetail> handleValidation(MethodArgumentNotValidException exception) {
    ProblemDetail problem =
        problem(HttpStatus.BAD_REQUEST, "Validation failed", "Request validation failed");
    Map<String, String> errors = new LinkedHashMap<>();
    for (FieldError error : exception.getBindingResult().getFieldErrors()) {
      errors.putIfAbsent(error.getField(), safeMessage(error.getDefaultMessage()));
    }
    exception
        .getBindingResult()
        .getGlobalErrors()
        .forEach(
            error ->
                errors.putIfAbsent(error.getObjectName(), safeMessage(error.getDefaultMessage())));
    problem.setProperty("errors", errors);
    return ResponseEntity.badRequest().body(problem);
  }

  @ExceptionHandler(HttpMessageNotReadableException.class)
  ResponseEntity<ProblemDetail> handleUnreadableBody(HttpMessageNotReadableException exception) {
    return response(HttpStatus.BAD_REQUEST, "Invalid request", "Request body is not valid JSON");
  }

  // The Diagnosis Service tells "secret not configured" from "service down" by this title.
  @ExceptionHandler(InternalAccessException.class)
  ResponseEntity<ProblemDetail> handleInternalAccess(InternalAccessException exception) {
    return response(exception.status(), "Internal access refused", exception.getMessage());
  }

  @ExceptionHandler(MissingRequestHeaderException.class)
  ResponseEntity<ProblemDetail> handleMissingRequestHeader(
      MissingRequestHeaderException exception) {
    return response(
        HttpStatus.BAD_REQUEST,
        "Invalid request",
        "Required request header '" + exception.getHeaderName() + "' is missing");
  }

  // A path or header that is not a UUID. Without this the catch-all below would answer 500.
  @ExceptionHandler(MethodArgumentTypeMismatchException.class)
  ResponseEntity<ProblemDetail> handleTypeMismatch(MethodArgumentTypeMismatchException exception) {
    return response(
        HttpStatus.BAD_REQUEST, "Invalid request", "The request could not be processed");
  }

  @ExceptionHandler(Exception.class)
  ResponseEntity<ProblemDetail> handleUnexpected(Exception exception) {
    // Spring's own web errors (404 no route, 405 wrong method) already carry a status and body.
    if (exception instanceof ErrorResponse errorResponse) {
      return ResponseEntity.status(errorResponse.getStatusCode()).body(errorResponse.getBody());
    }
    log.error("Unexpected request failure", exception);
    return response(
        HttpStatus.INTERNAL_SERVER_ERROR, "Internal server error", "An unexpected error occurred");
  }

  private static ResponseEntity<ProblemDetail> response(
      HttpStatus status, String title, String detail) {
    return ResponseEntity.status(status).body(problem(status, title, detail));
  }

  private static ProblemDetail problem(HttpStatus status, String title, String detail) {
    ProblemDetail problem = ProblemDetail.forStatusAndDetail(status, detail);
    problem.setTitle(title);
    problem.setType(URI.create("about:blank"));
    return problem;
  }

  private static String safeMessage(String message) {
    return message == null ? "invalid value" : message;
  }
}
