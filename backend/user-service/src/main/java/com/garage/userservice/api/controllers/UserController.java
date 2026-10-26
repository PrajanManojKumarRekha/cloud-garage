package com.garage.userservice.api.controllers;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.createuser.service.CreateUserService;
import com.garage.userservice.getorcreateuser.service.GetOrCreateUserService;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import com.garage.userservice.shared.identity.AuthenticatedIdentityResolver;
import com.garage.userservice.shared.identity.AuthenticatedProfileResolver;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/users")
public class UserController {

  private final CreateUserService createUserService;
  private final GetOrCreateUserService getOrCreateUserService;
  private final AuthenticatedIdentityResolver identityResolver;
  private final AuthenticatedProfileResolver profileResolver;

  public UserController(
      CreateUserService createUserService,
      GetOrCreateUserService getOrCreateUserService,
      AuthenticatedIdentityResolver identityResolver,
      AuthenticatedProfileResolver profileResolver) {
    this.createUserService = createUserService;
    this.getOrCreateUserService = getOrCreateUserService;
    this.identityResolver = identityResolver;
    this.profileResolver = profileResolver;
  }

  @PostMapping
  ResponseEntity<UserResponse> create(
      JwtAuthenticationToken authentication, @Valid @RequestBody CreateUserRequest request) {
    AuthenticatedIdentity identity = identityResolver.resolve(authentication);
    return ResponseEntity.status(HttpStatus.CREATED)
        .body(createUserService.create(identity, request));
  }

  @PutMapping("/me")
  UserResponse getOrCreateCurrentUser(JwtAuthenticationToken authentication) {
    AuthenticatedIdentity identity = identityResolver.resolve(authentication);
    return getOrCreateUserService.getOrCreate(
        identity, () -> profileResolver.resolve(authentication));
  }
}
