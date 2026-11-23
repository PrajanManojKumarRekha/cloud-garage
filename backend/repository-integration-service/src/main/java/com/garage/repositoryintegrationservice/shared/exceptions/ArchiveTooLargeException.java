package com.garage.repositoryintegrationservice.shared.exceptions;

/** A repository archive is larger than the size this service will pass on. */
public final class ArchiveTooLargeException extends RuntimeException {

  public ArchiveTooLargeException(long maxBytes) {
    super("The repository archive is larger than " + maxBytes + " bytes");
  }
}
