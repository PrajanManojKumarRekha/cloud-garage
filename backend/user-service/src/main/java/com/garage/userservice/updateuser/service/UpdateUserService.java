package com.garage.userservice.updateuser.service;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.domain.model.User;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.identityresolution.cache.IdentityCacheInvalidator;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import com.garage.userservice.updateuser.dto.UpdateUserRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class UpdateUserService {

  private final UserRepository repository;
  private final IdentityCacheInvalidator cacheInvalidator;

  public UpdateUserService(UserRepository repository, IdentityCacheInvalidator cacheInvalidator) {
    this.repository = repository;
    this.cacheInvalidator = cacheInvalidator;
  }

  @Transactional
  public UserResponse update(AuthenticatedIdentity identity, UpdateUserRequest request) {
    User user =
        repository
            .findByAuth0IssuerAndAuth0SubForUpdate(identity.issuer(), identity.subject())
            .orElseThrow(UserNotFoundException::new);

    if (user.getStatus() == UserStatus.DELETING) {
      throw new AccountDeletionInProgressException();
    }

    user.updateDisplayName(request.displayName());
    UserResponse response = UserResponse.from(repository.saveAndFlush(user));
    cacheInvalidator.invalidate(identity);
    return response;
  }
}
