package com.garage.userservice.api;

import com.garage.userservice.api.dto.ApiErrorResponse;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.exceptions.ProfileClaimsRequiredException;
import com.garage.userservice.shared.exceptions.UserAlreadyExistsException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
public class GlobalExceptionHandler {

  @ExceptionHandler(UserAlreadyExistsException.class)
  ResponseEntity<ApiErrorResponse> handleUserAlreadyExists(UserAlreadyExistsException exception) {
    return response(HttpStatus.CONFLICT, "USER_ALREADY_EXISTS", exception.getMessage());
  }

  @ExceptionHandler(AccountDeletionInProgressException.class)
  ResponseEntity<ApiErrorResponse> handleAccountDeletionInProgress(
      AccountDeletionInProgressException exception) {
    return response(
        HttpStatus.CONFLICT, "ACCOUNT_DELETION_IN_PROGRESS", exception.getMessage());
  }

  @ExceptionHandler(ProfileClaimsRequiredException.class)
  ResponseEntity<ApiErrorResponse> handleProfileClaimsRequired(
      ProfileClaimsRequiredException exception) {
    return response(
        HttpStatus.UNPROCESSABLE_ENTITY, "PROFILE_CLAIMS_REQUIRED", exception.getMessage());
  }

  @ExceptionHandler(UserNotFoundException.class)
  ResponseEntity<ApiErrorResponse> handleUserNotFound(UserNotFoundException exception) {
    return response(HttpStatus.NOT_FOUND, "USER_NOT_FOUND", exception.getMessage());
  }

  @ExceptionHandler({MethodArgumentNotValidException.class, HttpMessageNotReadableException.class})
  ResponseEntity<ApiErrorResponse> handleValidation(Exception exception) {
    return response(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Request validation failed");
  }

  private static ResponseEntity<ApiErrorResponse> response(
      HttpStatus status, String code, String message) {
    return ResponseEntity.status(status).body(new ApiErrorResponse(code, message));
  }
}
