package com.garage.userservice.updateuser.dto;

import com.fasterxml.jackson.annotation.JsonAnySetter;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record UpdateUserRequest(@NotBlank @Size(max = 255) String displayName) {

  public UpdateUserRequest {
    displayName = displayName == null ? null : displayName.trim();
  }

  @JsonAnySetter
  public void rejectUnknownProperty(String name, Object value) {
    throw new IllegalArgumentException("Unknown property: " + name);
  }
}
