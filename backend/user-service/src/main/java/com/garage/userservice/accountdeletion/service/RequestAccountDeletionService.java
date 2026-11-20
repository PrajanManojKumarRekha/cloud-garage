package com.garage.userservice.accountdeletion.service;

import com.garage.userservice.accountdeletion.dto.AccountDeletionAcceptedResponse;
import com.garage.userservice.accountdeletion.model.AccountDeletionJob;
import com.garage.userservice.accountdeletion.model.AccountDeletionJobStatus;
import com.garage.userservice.accountdeletion.repository.AccountDeletionJobRepository;
import com.garage.userservice.domain.model.User;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.identityresolution.cache.IdentityCacheInvalidator;
import com.garage.userservice.outbox.model.OutboxEvent;
import com.garage.userservice.outbox.repository.OutboxEventRepository;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import java.time.Instant;
import java.util.EnumSet;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class RequestAccountDeletionService {

  static final String AGGREGATE_TYPE = "ACCOUNT_DELETION";
  static final String EVENT_TYPE = "garage.account.deletion.requested.v1";
  private static final EnumSet<AccountDeletionJobStatus> ACTIVE_JOB_STATUSES =
      EnumSet.of(AccountDeletionJobStatus.PENDING, AccountDeletionJobStatus.PROCESSING);

  private final UserRepository userRepository;
  private final AccountDeletionJobRepository jobRepository;
  private final OutboxEventRepository outboxRepository;
  private final IdentityCacheInvalidator cacheInvalidator;

  public RequestAccountDeletionService(
      UserRepository userRepository,
      AccountDeletionJobRepository jobRepository,
      OutboxEventRepository outboxRepository,
      IdentityCacheInvalidator cacheInvalidator) {
    this.userRepository = userRepository;
    this.jobRepository = jobRepository;
    this.outboxRepository = outboxRepository;
    this.cacheInvalidator = cacheInvalidator;
  }

  @Transactional
  public AccountDeletionAcceptedResponse request(AuthenticatedIdentity identity) {
    User user =
        userRepository
            .findByAuth0IssuerAndAuth0SubForUpdate(identity.issuer(), identity.subject())
            .orElseThrow(UserNotFoundException::new);

    if (user.getStatus() == UserStatus.DELETING) {
      AccountDeletionAcceptedResponse response =
          jobRepository
              .findFirstByUserIdAndStatusInOrderByRequestedAtDesc(user.getId(), ACTIVE_JOB_STATUSES)
              .map(AccountDeletionAcceptedResponse::from)
              .orElseThrow(() -> new IllegalStateException("Deleting account has no deletion job"));
      cacheInvalidator.invalidate(identity);
      return response;
    }

    user.markDeleting();
    AccountDeletionJob job = jobRepository.saveAndFlush(new AccountDeletionJob(user.getId()));
    outboxRepository.save(
        new OutboxEvent(
            AGGREGATE_TYPE,
            job.getId(),
            EVENT_TYPE,
            payload(job.getId(), user.getId(), job.getRequestedAt())));
    cacheInvalidator.invalidate(identity);
    return AccountDeletionAcceptedResponse.from(job);
  }

  private static String payload(
      java.util.UUID deletionJobId, java.util.UUID garageUserId, Instant requestedAt) {
    return """
        {"schemaVersion":1,"eventType":"%s","deletionJobId":"%s","garageUserId":"%s","requestedAt":"%s"}
        """
        .formatted(EVENT_TYPE, deletionJobId, garageUserId, requestedAt)
        .strip();
  }
}
