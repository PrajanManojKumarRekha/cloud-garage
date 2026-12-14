package com.garage.userservice.getorcreateuser.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.createuser.service.CreateUserService;
import com.garage.userservice.identityresolution.service.IdentityResolutionService;
import com.garage.userservice.shared.exceptions.UserAlreadyExistsException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import java.util.UUID;
import java.util.function.Supplier;
import org.junit.jupiter.api.Test;

class GetOrCreateUserServiceTest {

  private final IdentityResolutionService identityResolutionService =
      mock(IdentityResolutionService.class);
  private final CreateUserService createUserService = mock(CreateUserService.class);
  private final GetOrCreateUserService service =
      new GetOrCreateUserService(identityResolutionService, createUserService);

  private final AuthenticatedIdentity identity =
      new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
  private final CreateUserRequest profile = new CreateUserRequest("alice@example.com", "Alice");

  @Test
  void returnsExistingUserWithoutResolvingProvisioningClaims() {
    UserResponse existing = response();
    @SuppressWarnings("unchecked")
    Supplier<CreateUserRequest> profileSupplier = mock(Supplier.class);
    given(identityResolutionService.resolveActive(identity)).willReturn(existing);

    UserResponse result = service.getOrCreate(identity, profileSupplier);

    assertThat(result).isSameAs(existing);
    verify(profileSupplier, never()).get();
    verify(createUserService, never()).create(identity, profile);
  }

  @Test
  void createsUserWhenIdentityIsMissing() {
    UserResponse created = response();
    given(identityResolutionService.resolveActive(identity)).willThrow(new UserNotFoundException());
    given(createUserService.create(identity, profile)).willReturn(created);

    UserResponse result = service.getOrCreate(identity, () -> profile);

    assertThat(result).isSameAs(created);
    verify(createUserService).create(identity, profile);
  }

  @Test
  void resolvesWinningUserAfterConcurrentCreation() {
    UserResponse winner = response();
    given(identityResolutionService.resolveActive(identity))
        .willThrow(new UserNotFoundException())
        .willReturn(winner);
    given(createUserService.create(identity, profile)).willThrow(new UserAlreadyExistsException());

    UserResponse result = service.getOrCreate(identity, () -> profile);

    assertThat(result).isSameAs(winner);
    verify(identityResolutionService, org.mockito.Mockito.times(2)).resolveActive(identity);
  }

  private static UserResponse response() {
    return new UserResponse(UUID.randomUUID(), "alice@example.com", "Alice");
  }
}
