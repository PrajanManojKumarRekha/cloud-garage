package com.garage.userservice.accountdeletion.repository;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.userservice.accountdeletion.model.AccountDeletionJob;
import com.garage.userservice.accountdeletion.model.AccountDeletionJobStatus;
import java.time.Instant;
import java.util.EnumSet;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.utility.DockerImageName;

@Testcontainers
@SpringBootTest(
    properties = {
      "JWT_ISSUER_URI=https://issuer.example/",
      "JWT_AUDIENCE=garage-api",
      "spring.security.oauth2.resourceserver.jwt.jwk-set-uri=https://issuer.example/.well-known/jwks.json"
    })
class AccountDeletionJobRepositoryIT {

  private static final EnumSet<AccountDeletionJobStatus> ACTIVE_STATUSES =
      EnumSet.of(AccountDeletionJobStatus.PENDING, AccountDeletionJobStatus.PROCESSING);

  @Container @ServiceConnection
  static final PostgreSQLContainer<?> POSTGRES =
      new PostgreSQLContainer<>(DockerImageName.parse("postgres:17-alpine"));

  @Autowired private AccountDeletionJobRepository repository;

  @Test
  void findsActiveJobWhileRetainingCompletedHistory() {
    UUID userId = UUID.randomUUID();
    AccountDeletionJob completed = repository.saveAndFlush(new AccountDeletionJob(userId));
    completed.markCompleted(Instant.parse("2026-10-27T17:00:00Z"));
    repository.saveAndFlush(completed);
    AccountDeletionJob active = repository.saveAndFlush(new AccountDeletionJob(userId));

    var result =
        repository.findFirstByUserIdAndStatusInOrderByRequestedAtDesc(userId, ACTIVE_STATUSES);

    assertThat(result).map(AccountDeletionJob::getId).contains(active.getId());
    assertThat(repository.findAll())
        .filteredOn(job -> job.getUserId().equals(userId))
        .extracting(AccountDeletionJob::getId)
        .containsExactlyInAnyOrder(completed.getId(), active.getId());
  }
}
