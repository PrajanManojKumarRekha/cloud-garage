package com.garage.userservice.identityresolution.service;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.identityresolution.cache.IdentityCacheService;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import org.springframework.stereotype.Service;

@Service
public class IdentityResolutionService {

  private final IdentityCacheService cacheService;

  public IdentityResolutionService(IdentityCacheService cacheService) {
    this.cacheService = cacheService;
  }

  public UserResponse resolve(AuthenticatedIdentity identity) {
    return cacheService.load(identity);
  }

  public UserResponse resolveActive(AuthenticatedIdentity identity) {
    UserResponse user = cacheService.load(identity);
    if (user.status() == UserStatus.DELETING) {
      throw new AccountDeletionInProgressException();
    }
    return user;
  }
}
