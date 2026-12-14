package com.garage.repositoryintegrationservice.domain.model;

import java.util.Locale;

/** Repository hosts this service connects to. */
public enum SourceControlProvider {
  GITHUB,
  BITBUCKET;

  /** Parses the lower-case value used in URLs; throws IllegalArgumentException if unknown. */
  public static SourceControlProvider fromValue(String value) {
    return valueOf(value.toUpperCase(Locale.ROOT));
  }

  public String toValue() {
    return name().toLowerCase(Locale.ROOT);
  }
}
