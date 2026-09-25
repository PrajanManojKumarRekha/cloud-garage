package com.garage.projectservice.domain.model;

import java.util.Locale;

public enum ArchitectureType {
  MONOLITH,
  MICROSERVICES,
  SERVERLESS,
  HYBRID,
  UNKNOWN;

  public static ArchitectureType fromValue(String value) {
    return valueOf(value.toUpperCase(Locale.ROOT));
  }

  public String toValue() {
    return name().toLowerCase(Locale.ROOT);
  }
}
