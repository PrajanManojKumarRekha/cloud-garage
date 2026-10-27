package com.garage.userservice.api.dto;

import com.garage.userservice.domain.model.User;
import com.garage.userservice.domain.model.UserStatus;
import java.util.UUID;

public record UserResponse(UUID id, String email, String displayName, UserStatus status) {

  public UserResponse(UUID id, String email, String displayName) {
    this(id, email, displayName, UserStatus.ACTIVE);
  }

  public static UserResponse from(User user) {
    return new UserResponse(
        user.getId(), user.getEmail(), user.getDisplayName(), user.getStatus());
  }
}
