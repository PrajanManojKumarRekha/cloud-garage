package com.garage.userservice.shared.identity;

import static org.assertj.core.api.Assertions.assertThat;

import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;

class AuthenticatedIdentityTest {

  private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

  @Test
  void trimsIssuerAndSubject() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("  https://issuer.example/  ", "  auth0|alice  ");

    assertThat(identity.issuer()).isEqualTo("https://issuer.example/");
    assertThat(identity.subject()).isEqualTo("auth0|alice");
    assertThat(validator.validate(identity)).isEmpty();
  }

  @Test
  void rejectsNullAndBlankIdentityParts() {
    assertThat(validator.validate(new AuthenticatedIdentity(null, null)))
        .extracting(violation -> violation.getPropertyPath().toString())
        .containsExactlyInAnyOrder("issuer", "subject");

    assertThat(validator.validate(new AuthenticatedIdentity("   ", "   ")))
        .extracting(violation -> violation.getPropertyPath().toString())
        .containsExactlyInAnyOrder("issuer", "subject");
  }

  @Test
  void enforcesIdentityStorageLimits() {
    assertThat(
            validator.validate(
                new AuthenticatedIdentity("i".repeat(2049), "s".repeat(256))))
        .extracting(violation -> violation.getPropertyPath().toString())
        .containsExactlyInAnyOrder("issuer", "subject");
  }
}
