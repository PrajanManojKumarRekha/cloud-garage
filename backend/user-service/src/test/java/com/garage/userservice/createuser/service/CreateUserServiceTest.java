package com.garage.userservice.createuser.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.domain.model.User;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.identityresolution.cache.IdentityCacheInvalidator;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.UserAlreadyExistsException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.dao.DataIntegrityViolationException;

@ExtendWith(MockitoExtension.class)
class CreateUserServiceTest {

  @Mock private UserRepository repository;
  @Mock private IdentityCacheInvalidator cacheInvalidator;

  @InjectMocks private CreateUserService service;

  @Test
  void createsAndPersistsUser() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    CreateUserRequest request = new CreateUserRequest("alice@example.com", "Alice");
    UUID userId = UUID.randomUUID();
    User persisted = persistedUser(userId, request.email(), request.displayName());
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(Optional.empty());
    given(repository.saveAndFlush(any(User.class))).willReturn(persisted);

    var response = service.create(identity, request);

    ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);
    verify(repository).saveAndFlush(userCaptor.capture());
    User saved = userCaptor.getValue();
    assertThat(saved.getAuth0Issuer()).isEqualTo(identity.issuer());
    assertThat(saved.getAuth0Sub()).isEqualTo(identity.subject());
    assertThat(saved.getEmail()).isEqualTo(request.email());
    assertThat(saved.getDisplayName()).isEqualTo(request.displayName());
    assertThat(saved.getStatus()).isEqualTo(UserStatus.ACTIVE);
    assertThat(response.id()).isEqualTo(userId);
    assertThat(response.email()).isEqualTo(request.email());
    assertThat(response.displayName()).isEqualTo(request.displayName());
    verify(cacheInvalidator).invalidate(identity);
  }

  @Test
  void rejectsExistingIdentityBeforeSaving() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    CreateUserRequest request = new CreateUserRequest("alice@example.com", "Alice");
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(
            Optional.of(new User(identity.issuer(), identity.subject(), "old@example.com", "Old")));

    assertThatThrownBy(() -> service.create(identity, request))
        .isInstanceOf(UserAlreadyExistsException.class)
        .hasMessage("A user already exists for this authenticated identity");

    verify(repository, never()).saveAndFlush(any());
    verify(cacheInvalidator, never()).invalidate(identity);
  }

  @Test
  void rejectsDeletingIdentityBeforeSaving() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    CreateUserRequest request = new CreateUserRequest("alice@example.com", "Alice");
    User deletingUser = new User(identity.issuer(), identity.subject(), "old@example.com", "Old");
    deletingUser.markDeleting();
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(Optional.of(deletingUser));

    assertThatThrownBy(() -> service.create(identity, request))
        .isInstanceOf(UserAlreadyExistsException.class);

    assertThat(deletingUser.getStatus()).isEqualTo(UserStatus.DELETING);
    verify(repository, never()).saveAndFlush(any());
    verify(cacheInvalidator, never()).invalidate(identity);
  }

  @Test
  void treatsSameSubjectFromDifferentIssuersAsDistinctIdentities() {
    AuthenticatedIdentity firstIdentity =
        new AuthenticatedIdentity("https://first.auth0.com/", "auth0|shared-subject");
    AuthenticatedIdentity secondIdentity =
        new AuthenticatedIdentity("https://second.auth0.com/", "auth0|shared-subject");
    CreateUserRequest request = new CreateUserRequest("user@example.com", "User");
    User firstPersisted = persistedUser(UUID.randomUUID(), request.email(), request.displayName());
    User secondPersisted = persistedUser(UUID.randomUUID(), request.email(), request.displayName());
    given(repository.findByAuth0IssuerAndAuth0Sub(any(), any())).willReturn(Optional.empty());
    given(repository.saveAndFlush(any(User.class))).willReturn(firstPersisted, secondPersisted);

    service.create(firstIdentity, request);
    service.create(secondIdentity, request);

    verify(repository)
        .findByAuth0IssuerAndAuth0Sub(firstIdentity.issuer(), firstIdentity.subject());
    verify(repository)
        .findByAuth0IssuerAndAuth0Sub(secondIdentity.issuer(), secondIdentity.subject());
    ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);
    verify(repository, times(2)).saveAndFlush(userCaptor.capture());
    assertThat(userCaptor.getAllValues())
        .extracting(User::getAuth0Issuer)
        .containsExactly(firstIdentity.issuer(), secondIdentity.issuer());
  }

  @Test
  void translatesDatabaseUniquenessRaceToDuplicateException() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");
    CreateUserRequest request = new CreateUserRequest("alice@example.com", "Alice");
    given(repository.findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject()))
        .willReturn(Optional.empty());
    given(repository.saveAndFlush(any(User.class)))
        .willThrow(new DataIntegrityViolationException("unique constraint violation"));

    assertThatThrownBy(() -> service.create(identity, request))
        .isInstanceOf(UserAlreadyExistsException.class)
        .hasCauseInstanceOf(DataIntegrityViolationException.class);
    verify(cacheInvalidator, never()).invalidate(identity);
  }

  private static User persistedUser(UUID id, String email, String displayName) {
    User user = mock(User.class);
    given(user.getId()).willReturn(id);
    given(user.getEmail()).willReturn(email);
    given(user.getDisplayName()).willReturn(displayName);
    return user;
  }
}
