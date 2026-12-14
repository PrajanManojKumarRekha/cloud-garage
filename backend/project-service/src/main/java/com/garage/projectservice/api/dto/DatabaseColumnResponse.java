package com.garage.projectservice.api.dto;

public record DatabaseColumnResponse(
    String name, String dataType, boolean nullable, boolean primaryKey) {
  // No additional record members.
}
