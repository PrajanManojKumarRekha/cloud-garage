package com.garage.userservice.identityresolution.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoMoreInteractions;

import com.garage.userservice.domain.model.User;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class IdentityResolutionServiceTest {

  @Mock private UserRepository repository;

  @InjectMocks private IdentityResolutionService service;

  @Test
  void returnsProfileForExistingIdentity() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    UUID userId = UUID.randomUUID();
    User user = persistedUser(userId, "alice@example.com", "Alice");
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(Optional.of(user));

    var response = service.resolve(identity);

    assertThat(response.id()).isEqualTo(userId);
    assertThat(response.email()).isEqualTo("alice@example.com");
    assertThat(response.displayName()).isEqualTo("Alice");
  }

  @Test
  void resolvesDeletingIdentityWithoutReactivatingIt() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    User user = new User(identity.issuer(), identity.subject(), "alice@example.com", "Alice");
    user.markDeleting();
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(Optional.of(user));

    var response = service.resolve(identity);

    assertThat(response.email()).isEqualTo("alice@example.com");
    assertThat(response.status()).isEqualTo(UserStatus.DELETING);
    assertThat(user.getStatus()).isEqualTo(UserStatus.DELETING);
  }

  @Test
  void rejectsDeletingIdentityWhenActiveAccountIsRequired() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    User user = new User(identity.issuer(), identity.subject(), "alice@example.com", "Alice");
    user.markDeleting();
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(Optional.of(user));

    assertThatThrownBy(() -> service.resolveActive(identity))
        .isInstanceOf(AccountDeletionInProgressException.class);

    assertThat(user.getStatus()).isEqualTo(UserStatus.DELETING);
  }

  @Test
  void throwsUserNotFoundWhenIdentityIsNotRegistered() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|missing");
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.resolve(identity))
        .isInstanceOf(UserNotFoundException.class)
        .hasMessage("No Garage account exists for this authenticated identity");

    verify(repository).findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject());
    verifyNoMoreInteractions(repository);
  }

  @Test
  void matchesUsingBothIssuerAndSubject() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://second.auth0.com/", "auth0|shared-subject");
    User user = persistedUser(UUID.randomUUID(), "user@example.com", "User");
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(Optional.of(user));

    service.resolve(identity);

    verify(repository)
        .findByAuth0IssuerAndAuth0Sub("https://second.auth0.com/", "auth0|shared-subject");
    verifyNoMoreInteractions(repository);
  }

  private static User persistedUser(UUID id, String email, String displayName) {
    User user = mock(User.class);
    given(user.getId()).willReturn(id);
    given(user.getEmail()).willReturn(email);
    given(user.getDisplayName()).willReturn(displayName);
    return user;
  }
}
