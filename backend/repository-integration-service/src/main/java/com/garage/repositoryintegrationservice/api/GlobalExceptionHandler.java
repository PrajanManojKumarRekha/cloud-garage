package com.garage.repositoryintegrationservice.api;

import com.garage.repositoryintegrationservice.shared.exceptions.InternalAccessException;
import java.net.URI;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.web.ErrorResponse;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/**
 * Turns exceptions into RFC 9457 problem responses in the same shape as Project Service, so other
 * Garage services can read errors from either one the same way.
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

  private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

  // The Diagnosis Service tells "secret not configured" from "service down" by this title.
  @ExceptionHandler(InternalAccessException.class)
  ResponseEntity<ProblemDetail> handleInternalAccess(InternalAccessException exception) {
    return response(exception.status(), "Internal access refused", exception.getMessage());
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
    ProblemDetail problem = ProblemDetail.forStatusAndDetail(status, detail);
    problem.setTitle(title);
    problem.setType(URI.create("about:blank"));
    return ResponseEntity.status(status).body(problem);
  }
}
