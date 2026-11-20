package com.garage.userservice.identityresolution.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoMoreInteractions;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.identityresolution.cache.IdentityCacheService;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class IdentityResolutionServiceTest {

  @Mock private IdentityCacheService cacheService;

  @InjectMocks private IdentityResolutionService service;

  @Test
  void returnsProfileForExistingIdentity() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    UUID userId = UUID.randomUUID();
    given(cacheService.load(identity))
        .willReturn(
            new UserResponse(userId, "alice@example.com", "Alice", UserStatus.ACTIVE));

    var response = service.resolve(identity);

    assertThat(response.id()).isEqualTo(userId);
    assertThat(response.email()).isEqualTo("alice@example.com");
    assertThat(response.displayName()).isEqualTo("Alice");
  }

  @Test
  void resolvesDeletingIdentityWithoutReactivatingIt() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    given(cacheService.load(identity))
        .willReturn(
            new UserResponse(
                UUID.randomUUID(), "alice@example.com", "Alice", UserStatus.DELETING));

    var response = service.resolve(identity);

    assertThat(response.email()).isEqualTo("alice@example.com");
    assertThat(response.status()).isEqualTo(UserStatus.DELETING);
  }

  @Test
  void rejectsDeletingIdentityWhenActiveAccountIsRequired() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    given(cacheService.load(identity))
        .willReturn(
            new UserResponse(
                UUID.randomUUID(), "alice@example.com", "Alice", UserStatus.DELETING));

    assertThatThrownBy(() -> service.resolveActive(identity))
        .isInstanceOf(AccountDeletionInProgressException.class);
  }

  @Test
  void throwsUserNotFoundWhenIdentityIsNotRegistered() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|missing");
    given(cacheService.load(identity)).willThrow(new UserNotFoundException());

    assertThatThrownBy(() -> service.resolve(identity))
        .isInstanceOf(UserNotFoundException.class)
        .hasMessage("No Garage account exists for this authenticated identity");

    verify(cacheService).load(identity);
    verifyNoMoreInteractions(cacheService);
  }

  @Test
  void matchesUsingBothIssuerAndSubject() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://second.auth0.com/", "auth0|shared-subject");
    given(cacheService.load(identity))
        .willReturn(
            new UserResponse(
                UUID.randomUUID(), "user@example.com", "User", UserStatus.ACTIVE));

    service.resolve(identity);

    verify(cacheService).load(identity);
    verifyNoMoreInteractions(cacheService);
  }
}
