package com.garage.userservice.shared.exceptions;

public class AccountDeletionInProgressException extends RuntimeException {

  public AccountDeletionInProgressException() {
    super("Account deletion is already in progress");
  }
}
