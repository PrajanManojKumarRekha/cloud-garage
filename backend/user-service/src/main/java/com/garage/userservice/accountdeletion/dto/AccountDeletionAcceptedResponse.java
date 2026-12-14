package com.garage.userservice.accountdeletion.dto;

import com.garage.userservice.accountdeletion.model.AccountDeletionJob;
import java.time.Instant;
import java.util.UUID;

public record AccountDeletionAcceptedResponse(
    UUID deletionJobId, String status, Instant requestedAt) {

  public static AccountDeletionAcceptedResponse from(AccountDeletionJob job) {
    return new AccountDeletionAcceptedResponse(
        job.getId(), job.getStatus().name(), job.getRequestedAt());
  }
}
