package com.garage.userservice.shared.identity;

import java.net.URL;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.stereotype.Component;

/** Resolves identity claims only from a JWT accepted by Spring Security. */
@Component
public class AuthenticatedIdentityResolver {

  public AuthenticatedIdentity resolve(JwtAuthenticationToken authentication) {
    URL issuer = authentication.getToken().getIssuer();
    String subject = authentication.getToken().getSubject();

    if (issuer == null || subject == null || subject.isBlank()) {
      throw new BadCredentialsException(
          "Authenticated JWT must contain issuer and subject claims");
    }

    return new AuthenticatedIdentity(issuer.toString(), subject);
  }
}
