package com.garage.repositoryintegrationservice.connectintegration.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record CallbackRequest(
    @NotBlank @Size(max = 4096) String code, @NotBlank @Size(max = 128) String state) {

  @Override
  public String toString() {
    return "CallbackRequest[code=<hidden>, state=<hidden>]";
  }
}
