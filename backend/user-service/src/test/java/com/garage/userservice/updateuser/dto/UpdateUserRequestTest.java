package com.garage.userservice.updateuser.dto;

import static org.assertj.core.api.Assertions.assertThat;

import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;

class UpdateUserRequestTest {

  private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

  @Test
  void trimsDisplayName() {
    var request = new UpdateUserRequest("  Alice Cooper  ");

    assertThat(request.displayName()).isEqualTo("Alice Cooper");
    assertThat(validator.validate(request)).isEmpty();
  }

  @Test
  void rejectsNullBlankAndOversizedDisplayNames() {
    assertThat(validator.validate(new UpdateUserRequest(null))).isNotEmpty();
    assertThat(validator.validate(new UpdateUserRequest("   "))).isNotEmpty();
    assertThat(validator.validate(new UpdateUserRequest("a".repeat(256)))).isNotEmpty();
  }
}
