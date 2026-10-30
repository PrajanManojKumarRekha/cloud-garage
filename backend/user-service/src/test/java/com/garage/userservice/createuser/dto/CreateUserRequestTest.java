package com.garage.userservice.createuser.dto;

import static org.assertj.core.api.Assertions.assertThat;

import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;

class CreateUserRequestTest {

  private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

  @Test
  void trimsEmailAndDisplayName() {
    CreateUserRequest request = new CreateUserRequest("  alice@example.com  ", "  Alice  ");

    assertThat(request.email()).isEqualTo("alice@example.com");
    assertThat(request.displayName()).isEqualTo("Alice");
    assertThat(validator.validate(request)).isEmpty();
  }

  @Test
  void rejectsMissingBlankAndMalformedValues() {
    assertThat(validator.validate(new CreateUserRequest(null, null)))
        .extracting(violation -> violation.getPropertyPath().toString())
        .contains("email", "displayName");

    assertThat(validator.validate(new CreateUserRequest("not-an-email", "   ")))
        .extracting(violation -> violation.getPropertyPath().toString())
        .contains("email", "displayName");
  }

  @Test
  void enforcesPersistedFieldLengthLimits() {
    assertThat(
            validator.validate(
                new CreateUserRequest("a".repeat(310) + "@example.com", "a".repeat(256))))
        .extracting(violation -> violation.getPropertyPath().toString())
        .contains("email", "displayName");
  }
}
