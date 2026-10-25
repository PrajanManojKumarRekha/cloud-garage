package com.garage.userservice.createuser.service;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.domain.model.User;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.UserAlreadyExistsException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CreateUserService {

  private final UserRepository repository;

  public CreateUserService(UserRepository repository) {
    this.repository = repository;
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
      return UserResponse.from(repository.saveAndFlush(user));
    } catch (DataIntegrityViolationException exception) {
      throw new UserAlreadyExistsException(exception);
    }
  }
}
