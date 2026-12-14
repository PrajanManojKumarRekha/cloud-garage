package com.garage.userservice.updateuser.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.userservice.domain.model.User;
import com.garage.userservice.identityresolution.cache.IdentityCacheInvalidator;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import com.garage.userservice.updateuser.dto.UpdateUserRequest;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class UpdateUserServiceTest {

  private static final AuthenticatedIdentity IDENTITY =
      new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");

  @Mock private UserRepository repository;
  @Mock private IdentityCacheInvalidator cacheInvalidator;

  @InjectMocks private UpdateUserService service;

  @Test
  void updatesAndPersistsOnlyDisplayName() {
    User user = new User(IDENTITY.issuer(), IDENTITY.subject(), "alice@example.com", "Alice");
    UpdateUserRequest request = new UpdateUserRequest("  Alice Cooper  ");
    given(repository.findByAuth0IssuerAndAuth0SubForUpdate(IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.of(user));
    given(repository.saveAndFlush(user)).willReturn(user);

    var response = service.update(IDENTITY, request);

    assertThat(user.getDisplayName()).isEqualTo("Alice Cooper");
    assertThat(user.getAuth0Issuer()).isEqualTo(IDENTITY.issuer());
    assertThat(user.getAuth0Sub()).isEqualTo(IDENTITY.subject());
    assertThat(user.getEmail()).isEqualTo("alice@example.com");
    assertThat(response.displayName()).isEqualTo("Alice Cooper");
    assertThat(response.email()).isEqualTo("alice@example.com");
    verify(repository).saveAndFlush(user);
    verify(cacheInvalidator).invalidate(IDENTITY);
  }

  @Test
  void throwsUserNotFoundWithoutPersistingWhenIdentityIsMissing() {
    given(repository.findByAuth0IssuerAndAuth0SubForUpdate(IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.update(IDENTITY, new UpdateUserRequest("Alice Cooper")))
        .isInstanceOf(UserNotFoundException.class)
        .hasMessage("No Garage account exists for this authenticated identity");

    verify(repository, never()).saveAndFlush(org.mockito.ArgumentMatchers.any());
    verify(cacheInvalidator, never()).invalidate(IDENTITY);
  }

  @Test
  void rejectsDeletingUserWithoutPersisting() {
    User user = new User(IDENTITY.issuer(), IDENTITY.subject(), "alice@example.com", "Alice");
    user.markDeleting();
    given(repository.findByAuth0IssuerAndAuth0SubForUpdate(IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.of(user));

    assertThatThrownBy(() -> service.update(IDENTITY, new UpdateUserRequest("Alice Cooper")))
        .isInstanceOf(AccountDeletionInProgressException.class);

    assertThat(user.getDisplayName()).isEqualTo("Alice");
    verify(repository, never()).saveAndFlush(org.mockito.ArgumentMatchers.any());
    verify(cacheInvalidator, never()).invalidate(IDENTITY);
  }
}
