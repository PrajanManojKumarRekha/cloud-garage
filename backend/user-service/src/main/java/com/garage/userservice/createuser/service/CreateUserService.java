package com.garage.userservice.createuser.service;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.domain.model.User;
import com.garage.userservice.identityresolution.cache.IdentityCacheInvalidator;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.UserAlreadyExistsException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CreateUserService {

  private final UserRepository repository;
  private final IdentityCacheInvalidator cacheInvalidator;

  public CreateUserService(UserRepository repository, IdentityCacheInvalidator cacheInvalidator) {
    this.repository = repository;
    this.cacheInvalidator = cacheInvalidator;
  }

  @Transactional
  public UserResponse create(AuthenticatedIdentity identity, CreateUserRequest request) {
    if (repository
        .findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject())
        .isPresent()) {
      throw new UserAlreadyExistsException();
    }

    User user =
        new User(identity.issuer(), identity.subject(), request.email(), request.displayName());
    try {
      UserResponse response = UserResponse.from(repository.saveAndFlush(user));
      cacheInvalidator.invalidate(identity);
      return response;
    } catch (DataIntegrityViolationException exception) {
      throw new UserAlreadyExistsException(exception);
    }
  }
}
