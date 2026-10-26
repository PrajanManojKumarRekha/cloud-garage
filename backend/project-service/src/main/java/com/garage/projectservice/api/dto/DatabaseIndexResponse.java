package com.garage.projectservice.api.dto;

import java.util.List;

public record DatabaseIndexResponse(String name, List<String> columns, boolean unique) {
  // No additional record members.
}
