package com.garage.userservice.shared.identity;

import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.shared.exceptions.ProfileClaimsRequiredException;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.stereotype.Component;

/** Resolves provisioning profile data only from a JWT accepted by Spring Security. */
@Component
public class AuthenticatedProfileResolver {

  public CreateUserRequest resolve(JwtAuthenticationToken authentication) {
    String email = trimmedClaim(authentication, "email");
    Boolean emailVerified = authentication.getToken().getClaim("email_verified");

    if (!isUsableEmail(email) || !Boolean.TRUE.equals(emailVerified)) {
      throw new ProfileClaimsRequiredException();
    }

    String displayName = trimmedClaim(authentication, "name");
    if (displayName == null) {
      displayName = trimmedClaim(authentication, "nickname");
    }
    if (displayName == null) {
      displayName =
          email.substring(0, email.indexOf('@') > 0 ? email.indexOf('@') : email.length());
    }
    if (displayName.isBlank() || displayName.length() > 255) {
      throw new ProfileClaimsRequiredException();
    }

    return new CreateUserRequest(email, displayName);
  }

  private static String trimmedClaim(JwtAuthenticationToken authentication, String claimName) {
    Object claim = authentication.getToken().getClaims().get(claimName);
    if (!(claim instanceof String value) || value.isBlank()) {
      return null;
    }
    return value.trim();
  }

  private static boolean isUsableEmail(String email) {
    if (email == null || email.length() > 320 || email.chars().anyMatch(Character::isWhitespace)) {
      return false;
    }
    int separator = email.indexOf('@');
    return separator > 0 && separator < email.length() - 1;
  }
}
