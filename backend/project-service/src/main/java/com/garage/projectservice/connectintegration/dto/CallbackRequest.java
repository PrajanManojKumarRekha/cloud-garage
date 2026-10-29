package com.garage.projectservice.connectintegration.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record CallbackRequest(
    @NotBlank @Size(max = 4096) String code, @NotBlank @Size(max = 128) String state) {

  // Records print every field by default; the one-time code must never reach logs.
  @Override
  public String toString() {
    return "CallbackRequest[code=<hidden>, state=<hidden>]";
  }
}
