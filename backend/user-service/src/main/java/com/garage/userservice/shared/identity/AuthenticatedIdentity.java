package com.garage.userservice.shared.identity;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/**
 * Carries identity claims obtained at a verified authentication trust boundary.
 *
 * <p>Creating an instance does not prove that its values are authentic. Callers must construct it
 * only from an issuer and subject that have already been verified, such as validated JWT claims.
 */
public record AuthenticatedIdentity(
    @NotBlank @Size(max = 2048) String issuer, @NotBlank @Size(max = 255) String subject) {

  public AuthenticatedIdentity {
    issuer = issuer == null ? null : issuer.trim();
    subject = subject == null ? null : subject.trim();
  }
}
