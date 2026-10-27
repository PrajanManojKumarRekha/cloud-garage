package com.garage.userservice.identityresolution.service;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.domain.model.User;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class IdentityResolutionService {

  private final UserRepository repository;

  public IdentityResolutionService(UserRepository repository) {
    this.repository = repository;
  }

  @Transactional(readOnly = true)
  public UserResponse resolve(AuthenticatedIdentity identity) {
    return UserResponse.from(find(identity));
  }

  @Transactional(readOnly = true)
  public UserResponse resolveActive(AuthenticatedIdentity identity) {
    User user = find(identity);
    if (user.getStatus() == UserStatus.DELETING) {
      throw new AccountDeletionInProgressException();
    }
    return UserResponse.from(user);
  }

  private User find(AuthenticatedIdentity identity) {
    return repository
        .findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject())
        .orElseThrow(UserNotFoundException::new);
  }
}
