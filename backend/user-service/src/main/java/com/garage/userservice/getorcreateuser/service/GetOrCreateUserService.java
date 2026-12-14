package com.garage.userservice.getorcreateuser.service;

import com.garage.userservice.api.dto.UserResponse;
import com.garage.userservice.createuser.dto.CreateUserRequest;
import com.garage.userservice.createuser.service.CreateUserService;
import com.garage.userservice.identityresolution.service.IdentityResolutionService;
import com.garage.userservice.shared.exceptions.UserAlreadyExistsException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import java.util.function.Supplier;
import org.springframework.stereotype.Service;

@Service
public class GetOrCreateUserService {

  private final IdentityResolutionService identityResolutionService;
  private final CreateUserService createUserService;

  public GetOrCreateUserService(
      IdentityResolutionService identityResolutionService, CreateUserService createUserService) {
    this.identityResolutionService = identityResolutionService;
    this.createUserService = createUserService;
  }

  /**
   * This method deliberately has no transaction. Each delegated call gets its own transaction, so a
   * uniqueness failure is rolled back before the winning row is resolved.
   */
  public UserResponse getOrCreate(
      AuthenticatedIdentity identity, Supplier<CreateUserRequest> profileSupplier) {
    try {
      return identityResolutionService.resolveActive(identity);
    } catch (UserNotFoundException exception) {
      try {
        return createUserService.create(identity, profileSupplier.get());
      } catch (UserAlreadyExistsException concurrentCreation) {
        return identityResolutionService.resolveActive(identity);
      }
    }
  }
}
