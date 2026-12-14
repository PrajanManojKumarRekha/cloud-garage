package com.garage.userservice.api.controllers;

import com.garage.userservice.accountdeletion.dto.AccountDeletionAcceptedResponse;
import com.garage.userservice.accountdeletion.service.RequestAccountDeletionService;
import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.createuser.service.CreateUserService;
import com.garage.userservice.getorcreateuser.service.GetOrCreateUserService;
import com.garage.userservice.identityresolution.service.IdentityResolutionService;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import com.garage.userservice.shared.identity.AuthenticatedIdentityResolver;
import com.garage.userservice.shared.identity.AuthenticatedProfileResolver;
import com.garage.userservice.updateuser.dto.UpdateUserRequest;
import com.garage.userservice.updateuser.service.UpdateUserService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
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
  private final IdentityResolutionService identityResolutionService;
  private final UpdateUserService updateUserService;
  private final RequestAccountDeletionService requestAccountDeletionService;
  private final AuthenticatedIdentityResolver identityResolver;
  private final AuthenticatedProfileResolver profileResolver;

  public UserController(
      CreateUserService createUserService,
      GetOrCreateUserService getOrCreateUserService,
      IdentityResolutionService identityResolutionService,
      UpdateUserService updateUserService,
      RequestAccountDeletionService requestAccountDeletionService,
      AuthenticatedIdentityResolver identityResolver,
      AuthenticatedProfileResolver profileResolver) {
    this.createUserService = createUserService;
    this.getOrCreateUserService = getOrCreateUserService;
    this.identityResolutionService = identityResolutionService;
    this.updateUserService = updateUserService;
    this.requestAccountDeletionService = requestAccountDeletionService;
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

  @PatchMapping("/me")
  UserResponse updateCurrentUser(
      JwtAuthenticationToken authentication, @Valid @RequestBody UpdateUserRequest request) {
    AuthenticatedIdentity identity = identityResolver.resolve(authentication);
    return updateUserService.update(identity, request);
  }

  @GetMapping("/me")
  UserResponse getCurrentUser(JwtAuthenticationToken authentication) {
    AuthenticatedIdentity identity = identityResolver.resolve(authentication);
    return identityResolutionService.resolve(identity);
  }

  @DeleteMapping("/me")
  ResponseEntity<AccountDeletionAcceptedResponse> deleteCurrentUser(
      JwtAuthenticationToken authentication) {
    AuthenticatedIdentity identity = identityResolver.resolve(authentication);
    AccountDeletionAcceptedResponse response = requestAccountDeletionService.request(identity);
    return ResponseEntity.accepted().body(response);
  }
}
