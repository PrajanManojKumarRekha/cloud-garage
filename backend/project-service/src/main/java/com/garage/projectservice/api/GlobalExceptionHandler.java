package com.garage.projectservice.api;

import com.garage.projectservice.shared.exceptions.ComponentInUseException;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ComponentRelationshipAlreadyExistsException;
import com.garage.projectservice.shared.exceptions.ComponentRelationshipNotFoundException;
import com.garage.projectservice.shared.exceptions.DatabaseTableNotFoundException;
import com.garage.projectservice.shared.exceptions.IntegrationNotFoundException;
import com.garage.projectservice.shared.exceptions.InternalAccessException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import com.garage.projectservice.shared.exceptions.ProviderCommunicationException;
import com.garage.projectservice.shared.exceptions.RepositoryCredentialUnavailableException;
import com.garage.projectservice.shared.exceptions.RepositoryInUseException;
import com.garage.projectservice.shared.exceptions.RepositoryNotFoundException;
import java.net.URI;
import java.util.LinkedHashMap;
import java.util.Map;
import lombok.extern.slf4j.Slf4j;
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

@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {

  @ExceptionHandler(ProjectNotFoundException.class)
  ResponseEntity<ProblemDetail> handleNotFound(ProjectNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Project not found", exception.getMessage());
  }

  @ExceptionHandler(RepositoryNotFoundException.class)
  ResponseEntity<ProblemDetail> handleRepositoryNotFound(RepositoryNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Repository not found", exception.getMessage());
  }

  @ExceptionHandler(ComponentNotFoundException.class)
  ResponseEntity<ProblemDetail> handleComponentNotFound(ComponentNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Component not found", exception.getMessage());
  }

  @ExceptionHandler(ComponentRelationshipNotFoundException.class)
  ResponseEntity<ProblemDetail> handleComponentRelationshipNotFound(
      ComponentRelationshipNotFoundException exception) {
    return response(
        HttpStatus.NOT_FOUND, "Component relationship not found", exception.getMessage());
  }

  @ExceptionHandler(ComponentRelationshipAlreadyExistsException.class)
  ResponseEntity<ProblemDetail> handleComponentRelationshipAlreadyExists(
      ComponentRelationshipAlreadyExistsException exception) {
    return response(
        HttpStatus.CONFLICT, "Component relationship already exists", exception.getMessage());
  }

  @ExceptionHandler(DatabaseTableNotFoundException.class)
  ResponseEntity<ProblemDetail> handleDatabaseTableNotFound(
      DatabaseTableNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Database table not found", exception.getMessage());
  }

  @ExceptionHandler(ComponentInUseException.class)
  ResponseEntity<ProblemDetail> handleComponentInUse(ComponentInUseException exception) {
    return response(HttpStatus.CONFLICT, "Component in use", exception.getMessage());
  }

  @ExceptionHandler(RepositoryInUseException.class)
  ResponseEntity<ProblemDetail> handleRepositoryInUse(RepositoryInUseException exception) {
    return response(HttpStatus.CONFLICT, "Repository in use", exception.getMessage());
  }

  @ExceptionHandler(InvalidRequestException.class)
  ResponseEntity<ProblemDetail> handleInvalidRequest(InvalidRequestException exception) {
    return response(HttpStatus.BAD_REQUEST, "Invalid request", exception.getMessage());
  }

  @ExceptionHandler(IntegrationNotFoundException.class)
  ResponseEntity<ProblemDetail> handleIntegrationNotFound(IntegrationNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "Integration not found", exception.getMessage());
  }

  @ExceptionHandler(InternalAccessException.class)
  ResponseEntity<ProblemDetail> handleInternalAccess(InternalAccessException exception) {
    return response(exception.status(), "Internal access refused", exception.getMessage());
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

  @ExceptionHandler(MissingRequestHeaderException.class)
  ResponseEntity<ProblemDetail> handleMissingRequestHeader(
      MissingRequestHeaderException exception) {
    log.warn("Required request header is missing: {}", exception.getHeaderName());
    return response(
        HttpStatus.BAD_REQUEST,
        "Invalid request",
        "Required request header '" + exception.getHeaderName() + "' is missing");
  }

  @ExceptionHandler(MethodArgumentTypeMismatchException.class)
  ResponseEntity<ProblemDetail> handleInvalidHttpInput(Exception exception) {
    return response(
        HttpStatus.BAD_REQUEST, "Invalid request", "The request could not be processed");
  }

  @ExceptionHandler(Exception.class)
  ResponseEntity<ProblemDetail> handleUnexpected(Exception exception) {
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
