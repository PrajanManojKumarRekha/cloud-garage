package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;

import com.garage.userservice.domain.model.User;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.repository.UserRepository;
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
class IdentityCacheServiceTest {

  private static final AuthenticatedIdentity IDENTITY =
      new AuthenticatedIdentity("https://issuer.example/", "auth0|alice");

  @Mock private UserRepository repository;

  @InjectMocks private IdentityCacheService service;

  @Test
  void loadsCompleteUserResponseFromPostgres() {
    UUID userId = UUID.randomUUID();
    User user = org.mockito.Mockito.mock(User.class);
    given(user.getId()).willReturn(userId);
    given(user.getEmail()).willReturn("alice@example.com");
    given(user.getDisplayName()).willReturn("Alice");
    given(user.getStatus()).willReturn(UserStatus.ACTIVE);
    given(repository.findByAuth0IssuerAndAuth0Sub(IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.of(user));

    var response = service.load(IDENTITY);

    assertThat(response.id()).isEqualTo(userId);
    assertThat(response.email()).isEqualTo("alice@example.com");
    assertThat(response.displayName()).isEqualTo("Alice");
    assertThat(response.status()).isEqualTo(UserStatus.ACTIVE);
  }

  @Test
  void preservesDeletingStatus() {
    User user = new User(IDENTITY.issuer(), IDENTITY.subject(), "alice@example.com", "Alice");
    user.markDeleting();
    given(repository.findByAuth0IssuerAndAuth0Sub(IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.of(user));

    assertThat(service.load(IDENTITY).status()).isEqualTo(UserStatus.DELETING);
  }

  @Test
  void missingUserThrowsInsteadOfReturningCacheableNull() {
    given(repository.findByAuth0IssuerAndAuth0Sub(IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.load(IDENTITY)).isInstanceOf(UserNotFoundException.class);
  }
}
