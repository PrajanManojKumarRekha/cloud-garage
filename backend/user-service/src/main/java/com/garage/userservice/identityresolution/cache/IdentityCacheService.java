package com.garage.userservice.identityresolution.cache;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.config.IdentityCacheConfiguration;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Loads identity mappings from PostgreSQL on cache misses. */
@Service
public class IdentityCacheService {

  private final UserRepository repository;

  public IdentityCacheService(UserRepository repository) {
    this.repository = repository;
  }

  @Cacheable(
      cacheNames = IdentityCacheConfiguration.IDENTITY_CACHE_NAME,
      key = "@identityCacheKeyGenerator.generate(#identity)",
      condition = "@identityCacheInvalidator.isCacheTrusted(#identity)",
      sync = true)
  @Transactional(readOnly = true)
  public UserResponse load(AuthenticatedIdentity identity) {
    return repository
        .findByAuth0IssuerAndAuth0Sub(identity.issuer(), identity.subject())
        .map(UserResponse::from)
        .orElseThrow(UserNotFoundException::new);
  }
}
