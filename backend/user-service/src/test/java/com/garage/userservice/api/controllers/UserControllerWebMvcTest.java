package com.garage.userservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.garage.userservice.accountdeletion.dto.AccountDeletionAcceptedResponse;
import com.garage.userservice.accountdeletion.service.RequestAccountDeletionService;
import com.garage.userservice.api.GlobalExceptionHandler;
import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.config.SecurityConfig;
import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.createuser.service.CreateUserService;
import com.garage.userservice.getorcreateuser.service.GetOrCreateUserService;
import com.garage.userservice.identityresolution.service.IdentityResolutionService;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.exceptions.UserAlreadyExistsException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import com.garage.userservice.shared.identity.AuthenticatedIdentityResolver;
import com.garage.userservice.shared.identity.AuthenticatedProfileResolver;
import com.garage.userservice.updateuser.service.UpdateUserService;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(
    controllers = UserController.class,
    properties = {
      "JWT_ISSUER_URI=https://issuer.example/",
      "JWT_AUDIENCE=garage-api",
      "spring.security.oauth2.resourceserver.jwt.jwk-set-uri=https://issuer.example/.well-known/jwks.json"
    })
@Import({
  SecurityConfig.class,
  GlobalExceptionHandler.class,
  AuthenticatedIdentityResolver.class,
  AuthenticatedProfileResolver.class
})
class UserControllerWebMvcTest {

  private static final String ISSUER = "https://garage.us.auth0.com/";
  private static final String SUBJECT = "auth0|alice";
  private static final UUID USER_ID = UUID.fromString("4a6db4d3-7b08-4fd5-93fa-956a34796b02");

  @Autowired private MockMvc mvc;

  @MockitoBean private CreateUserService createUserService;

  @MockitoBean private GetOrCreateUserService getOrCreateUserService;

  @MockitoBean private IdentityResolutionService identityResolutionService;

  @MockitoBean private UpdateUserService updateUserService;

  @MockitoBean private RequestAccountDeletionService requestAccountDeletionService;

  @MockitoBean private JwtDecoder jwtDecoder;

  @Test
  void registersAuthenticatedUser() throws Exception {
    given(createUserService.create(any(), any()))
        .willReturn(new UserResponse(USER_ID, "alice@example.com", "Alice"));

    mvc.perform(
            post("/api/v1/users")
                .with(jwt().jwt(token -> token.issuer(ISSUER).subject(SUBJECT)))
                .header("X-Auth0-Issuer", "https://attacker.example/")
                .header("X-Auth0-Sub", "auth0|attacker")
                .header("X-User-Id", UUID.randomUUID().toString())
                .contentType(MediaType.APPLICATION_JSON)
                .content(validRequest()))
        .andExpect(status().isCreated())
        .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
        .andExpect(jsonPath("$.id").value(USER_ID.toString()))
        .andExpect(jsonPath("$.email").value("alice@example.com"))
        .andExpect(jsonPath("$.displayName").value("Alice"));

    ArgumentCaptor<AuthenticatedIdentity> identityCaptor =
        ArgumentCaptor.forClass(AuthenticatedIdentity.class);
    ArgumentCaptor<CreateUserRequest> requestCaptor =
        ArgumentCaptor.forClass(CreateUserRequest.class);
    verify(createUserService).create(identityCaptor.capture(), requestCaptor.capture());
    assertThat(identityCaptor.getValue().issuer()).isEqualTo(ISSUER);
    assertThat(identityCaptor.getValue().subject()).isEqualTo(SUBJECT);
    assertThat(requestCaptor.getValue().email()).isEqualTo("alice@example.com");
  }

  @Test
  void provisionsCurrentUserFromVerifiedJwtClaims() throws Exception {
    given(getOrCreateUserService.getOrCreate(any(), any()))
        .willAnswer(
            invocation -> {
              @SuppressWarnings("unchecked")
              java.util.function.Supplier<CreateUserRequest> profileSupplier =
                  invocation.getArgument(1);
              CreateUserRequest profile = profileSupplier.get();
              assertThat(profile.email()).isEqualTo("alice@example.com");
              assertThat(profile.displayName()).isEqualTo("Alice");
              return new UserResponse(USER_ID, profile.email(), profile.displayName());
            });

    mvc.perform(
            put("/api/v1/users/me")
                .with(
                    jwt()
                        .jwt(
                            token ->
                                authenticatedClaims(token)
                                    .claim("email", "alice@example.com")
                                    .claim("email_verified", true)
                                    .claim("name", "Alice")))
                .header("X-Auth0-Issuer", "https://attacker.example/")
                .header("X-Auth0-Sub", "auth0|attacker"))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.id").value(USER_ID.toString()))
        .andExpect(jsonPath("$.email").value("alice@example.com"))
        .andExpect(jsonPath("$.status").value("ACTIVE"));

    ArgumentCaptor<AuthenticatedIdentity> identityCaptor =
        ArgumentCaptor.forClass(AuthenticatedIdentity.class);
    verify(getOrCreateUserService).getOrCreate(identityCaptor.capture(), any());
    assertThat(identityCaptor.getValue()).isEqualTo(new AuthenticatedIdentity(ISSUER, SUBJECT));
  }

  @Test
  void rejectsProvisioningWhileAccountDeletionIsInProgress() throws Exception {
    given(getOrCreateUserService.getOrCreate(any(), any()))
        .willThrow(new AccountDeletionInProgressException());

    mvc.perform(put("/api/v1/users/me").with(jwt().jwt(this::authenticatedClaims)))
        .andExpect(status().isConflict())
        .andExpect(jsonPath("$.code").value("ACCOUNT_DELETION_IN_PROGRESS"));
  }

  @Test
  void returnsUnprocessableEntityWhenFirstProvisioningNeedsProfileClaims() throws Exception {
    given(getOrCreateUserService.getOrCreate(any(), any()))
        .willAnswer(
            invocation -> {
              @SuppressWarnings("unchecked")
              java.util.function.Supplier<CreateUserRequest> profileSupplier =
                  invocation.getArgument(1);
              return profileSupplier.get();
            });

    mvc.perform(put("/api/v1/users/me").with(jwt().jwt(this::authenticatedClaims)))
        .andExpect(status().isUnprocessableEntity())
        .andExpect(jsonPath("$.code").value("PROFILE_CLAIMS_REQUIRED"));
  }

  @Test
  void returnsConflictWhenIdentityAlreadyExists() throws Exception {
    given(createUserService.create(any(), any())).willThrow(new UserAlreadyExistsException());

    mvc.perform(
            post("/api/v1/users")
                .with(jwt().jwt(this::authenticatedClaims))
                .contentType(MediaType.APPLICATION_JSON)
                .content(validRequest()))
        .andExpect(status().isConflict())
        .andExpect(jsonPath("$.code").value("USER_ALREADY_EXISTS"))
        .andExpect(
            jsonPath("$.message").value("A user already exists for this authenticated identity"));
  }

  @Test
  void rejectsInvalidRegistrationRequest() throws Exception {
    mvc.perform(
            post("/api/v1/users")
                .with(jwt().jwt(this::authenticatedClaims))
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"email\":\"not-an-email\",\"displayName\":\" \"}"))
        .andExpect(status().isBadRequest())
        .andExpect(jsonPath("$.code").value("VALIDATION_ERROR"))
        .andExpect(jsonPath("$.message").value("Request validation failed"));

    verify(createUserService, never()).create(any(), any());
  }

  @Test
  void requiresAuthenticationForUserEndpoints() throws Exception {
    mvc.perform(
            post("/api/v1/users").contentType(MediaType.APPLICATION_JSON).content(validRequest()))
        .andExpect(status().isUnauthorized());
    mvc.perform(put("/api/v1/users/me")).andExpect(status().isUnauthorized());
    mvc.perform(get("/api/v1/users/me")).andExpect(status().isUnauthorized());
    mvc.perform(delete("/api/v1/users/me")).andExpect(status().isUnauthorized());
    mvc.perform(
            patch("/api/v1/users/me")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"displayName\":\"Alice Cooper\"}"))
        .andExpect(status().isUnauthorized());

    verify(createUserService, never()).create(any(), any());
    verify(identityResolutionService, never()).resolve(any());
    verify(updateUserService, never()).update(any(), any());
    verify(requestAccountDeletionService, never()).request(any());
  }

  @Test
  void acceptsAuthenticatedAccountDeletionAndIgnoresSpoofedIdentityHeaders() throws Exception {
    UUID jobId = UUID.fromString("87fa9df5-1d54-46c9-b403-24ad50591b42");
    Instant requestedAt = Instant.parse("2026-10-27T16:30:00Z");
    given(requestAccountDeletionService.request(any()))
        .willReturn(new AccountDeletionAcceptedResponse(jobId, "PENDING", requestedAt));

    mvc.perform(
            delete("/api/v1/users/me")
                .with(jwt().jwt(this::authenticatedClaims))
                .header("X-User-Id", UUID.randomUUID().toString())
                .header("X-Auth0-Issuer", "https://attacker.example/")
                .header("X-Auth0-Sub", "auth0|attacker"))
        .andExpect(status().isAccepted())
        .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
        .andExpect(jsonPath("$.deletionJobId").value(jobId.toString()))
        .andExpect(jsonPath("$.status").value("PENDING"))
        .andExpect(jsonPath("$.requestedAt").value(requestedAt.toString()));

    ArgumentCaptor<AuthenticatedIdentity> identityCaptor =
        ArgumentCaptor.forClass(AuthenticatedIdentity.class);
    verify(requestAccountDeletionService).request(identityCaptor.capture());
    assertThat(identityCaptor.getValue()).isEqualTo(new AuthenticatedIdentity(ISSUER, SUBJECT));
  }

  @Test
  void returnsNotFoundWhenRequestingDeletionForMissingAccount() throws Exception {
    given(requestAccountDeletionService.request(any())).willThrow(new UserNotFoundException());

    mvc.perform(delete("/api/v1/users/me").with(jwt().jwt(this::authenticatedClaims)))
        .andExpect(status().isNotFound())
        .andExpect(jsonPath("$.code").value("USER_NOT_FOUND"));
  }

  @Test
  void returnsCurrentUserFromVerifiedIdentity() throws Exception {
    given(identityResolutionService.resolve(any()))
        .willReturn(new UserResponse(USER_ID, "alice@example.com", "Alice"));

    mvc.perform(get("/api/v1/users/me").with(jwt().jwt(this::authenticatedClaims)))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.id").value(USER_ID.toString()))
        .andExpect(jsonPath("$.email").value("alice@example.com"))
        .andExpect(jsonPath("$.displayName").value("Alice"));

    ArgumentCaptor<AuthenticatedIdentity> identityCaptor =
        ArgumentCaptor.forClass(AuthenticatedIdentity.class);
    verify(identityResolutionService).resolve(identityCaptor.capture());
    assertThat(identityCaptor.getValue()).isEqualTo(new AuthenticatedIdentity(ISSUER, SUBJECT));
  }

  @Test
  void returnsNotFoundWithoutProvisioningWhenCurrentUserDoesNotExist() throws Exception {
    given(identityResolutionService.resolve(any())).willThrow(new UserNotFoundException());

    mvc.perform(get("/api/v1/users/me").with(jwt().jwt(this::authenticatedClaims)))
        .andExpect(status().isNotFound())
        .andExpect(jsonPath("$.code").value("USER_NOT_FOUND"));

    verify(getOrCreateUserService, never()).getOrCreate(any(), any());
    verify(createUserService, never()).create(any(), any());
  }

  @Test
  void ignoresSpoofedUserIdWhenReadingCurrentUser() throws Exception {
    given(identityResolutionService.resolve(any()))
        .willReturn(new UserResponse(USER_ID, "alice@example.com", "Alice"));

    mvc.perform(
            get("/api/v1/users/me")
                .with(jwt().jwt(this::authenticatedClaims))
                .header("X-User-Id", UUID.randomUUID().toString())
                .header("X-Auth0-Issuer", "https://attacker.example/")
                .header("X-Auth0-Sub", "auth0|bob"))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.id").value(USER_ID.toString()))
        .andExpect(jsonPath("$.email").value("alice@example.com"));

    ArgumentCaptor<AuthenticatedIdentity> identityCaptor =
        ArgumentCaptor.forClass(AuthenticatedIdentity.class);
    verify(identityResolutionService).resolve(identityCaptor.capture());
    assertThat(identityCaptor.getValue()).isEqualTo(new AuthenticatedIdentity(ISSUER, SUBJECT));
  }

  @Test
  void rejectsCurrentUserRequestWhenAuthenticatedJwtHasNoSubject() throws Exception {
    mvc.perform(
            get("/api/v1/users/me")
                .with(
                    jwt()
                        .jwt(token -> token.issuer(ISSUER).claims(claims -> claims.remove("sub")))))
        .andExpect(status().isUnauthorized());

    verify(identityResolutionService, never()).resolve(any());
  }

  @Test
  void updatesAuthenticatedUsersDisplayName() throws Exception {
    given(updateUserService.update(any(), any()))
        .willReturn(new UserResponse(USER_ID, "alice@example.com", "Alice Cooper"));

    mvc.perform(
            patch("/api/v1/users/me")
                .with(jwt().jwt(this::authenticatedClaims))
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"displayName\":\"  Alice Cooper  \"}"))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.id").value(USER_ID.toString()))
        .andExpect(jsonPath("$.email").value("alice@example.com"))
        .andExpect(jsonPath("$.displayName").value("Alice Cooper"));

    ArgumentCaptor<AuthenticatedIdentity> identityCaptor =
        ArgumentCaptor.forClass(AuthenticatedIdentity.class);
    ArgumentCaptor<com.garage.userservice.updateuser.dto.UpdateUserRequest> requestCaptor =
        ArgumentCaptor.forClass(com.garage.userservice.updateuser.dto.UpdateUserRequest.class);
    verify(updateUserService).update(identityCaptor.capture(), requestCaptor.capture());
    assertThat(identityCaptor.getValue()).isEqualTo(new AuthenticatedIdentity(ISSUER, SUBJECT));
    assertThat(requestCaptor.getValue().displayName()).isEqualTo("Alice Cooper");
  }

  @Test
  void rejectsInvalidUpdateRequests() throws Exception {
    for (String body :
        new String[] {
          "{}",
          "{\"displayName\":null}",
          "{\"displayName\":\"   \"}",
          "{\"displayName\":\"" + "a".repeat(256) + "\"}",
          "{\"displayName\":"
        }) {
      mvc.perform(
              patch("/api/v1/users/me")
                  .with(jwt().jwt(this::authenticatedClaims))
                  .contentType(MediaType.APPLICATION_JSON)
                  .content(body))
          .andExpect(status().isBadRequest())
          .andExpect(jsonPath("$.code").value("VALIDATION_ERROR"));
    }

    verify(updateUserService, never()).update(any(), any());
  }

  @Test
  void rejectsUnknownUpdateProperties() throws Exception {
    mvc.perform(
            patch("/api/v1/users/me")
                .with(jwt().jwt(this::authenticatedClaims))
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"displayName\":\"Alice\",\"email\":\"attacker@example.com\"}"))
        .andExpect(status().isBadRequest())
        .andExpect(jsonPath("$.code").value("VALIDATION_ERROR"));

    verify(updateUserService, never()).update(any(), any());
  }

  @Test
  void returnsNotFoundWhenAuthenticatedUserDoesNotExist() throws Exception {
    given(updateUserService.update(any(), any())).willThrow(new UserNotFoundException());

    mvc.perform(
            patch("/api/v1/users/me")
                .with(jwt().jwt(this::authenticatedClaims))
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"displayName\":\"Alice Cooper\"}"))
        .andExpect(status().isNotFound())
        .andExpect(jsonPath("$.code").value("USER_NOT_FOUND"))
        .andExpect(
            jsonPath("$.message")
                .value("No Garage account exists for this authenticated identity"));
  }

  @Test
  void ignoresSpoofedUserIdWhenUpdating() throws Exception {
    given(updateUserService.update(any(), any()))
        .willReturn(new UserResponse(USER_ID, "alice@example.com", "Alice Cooper"));

    mvc.perform(
            patch("/api/v1/users/me")
                .with(jwt().jwt(this::authenticatedClaims))
                .header("X-User-Id", UUID.randomUUID().toString())
                .header("X-Auth0-Issuer", "https://attacker.example/")
                .header("X-Auth0-Sub", "auth0|attacker")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"displayName\":\"Alice Cooper\"}"))
        .andExpect(status().isOk());

    ArgumentCaptor<AuthenticatedIdentity> identityCaptor =
        ArgumentCaptor.forClass(AuthenticatedIdentity.class);
    verify(updateUserService).update(identityCaptor.capture(), any());
    assertThat(identityCaptor.getValue()).isEqualTo(new AuthenticatedIdentity(ISSUER, SUBJECT));
  }

  private org.springframework.security.oauth2.jwt.Jwt.Builder authenticatedClaims(
      org.springframework.security.oauth2.jwt.Jwt.Builder token) {
    return token.issuer(ISSUER).subject(SUBJECT);
  }

  private static String validRequest() {
    return """
        {
          "email": "alice@example.com",
          "displayName": "Alice"
        }
        """;
  }
}
