package com.garage.projectservice.shared.exceptions;

import java.util.UUID;

public final class DatabaseTableNotFoundException extends RuntimeException {

  public DatabaseTableNotFoundException(UUID databaseTableId) {
    super("Database table " + databaseTableId + " was not found");
  }
}
