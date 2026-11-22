package com.garage.userservice.accountdeletion.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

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
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class RequestAccountDeletionServiceTest {

  private static final UUID USER_ID = UUID.fromString("4a6db4d3-7b08-4fd5-93fa-956a34796b02");
  private static final UUID JOB_ID = UUID.fromString("87fa9df5-1d54-46c9-b403-24ad50591b42");
  private static final Instant REQUESTED_AT = Instant.parse("2026-10-27T16:30:00Z");
  private static final AuthenticatedIdentity IDENTITY =
      new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");

  @Mock private UserRepository userRepository;
  @Mock private AccountDeletionJobRepository jobRepository;
  @Mock private OutboxEventRepository outboxRepository;
  @Mock private IdentityCacheInvalidator cacheInvalidator;

  @InjectMocks private RequestAccountDeletionService service;

  @Test
  void marksActiveUserDeletingAndPersistsJobAndOutboxEvent() {
    User user = activeUser();
    AccountDeletionJob persistedJob = persistedJob();
    given(
            userRepository.findByAuth0IssuerAndAuth0SubForUpdate(
                IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.of(user));
    given(jobRepository.saveAndFlush(org.mockito.ArgumentMatchers.any(AccountDeletionJob.class)))
        .willReturn(persistedJob);

    var response = service.request(IDENTITY);

    assertThat(user.getStatus()).isEqualTo(UserStatus.DELETING);
    assertThat(response.deletionJobId()).isEqualTo(JOB_ID);
    assertThat(response.status()).isEqualTo("PENDING");
    assertThat(response.requestedAt()).isEqualTo(REQUESTED_AT);
    ArgumentCaptor<AccountDeletionJob> jobCaptor =
        ArgumentCaptor.forClass(AccountDeletionJob.class);
    verify(jobRepository).saveAndFlush(jobCaptor.capture());
    assertThat(jobCaptor.getValue().getUserId()).isEqualTo(USER_ID);
    ArgumentCaptor<OutboxEvent> eventCaptor = ArgumentCaptor.forClass(OutboxEvent.class);
    verify(outboxRepository).save(eventCaptor.capture());
    assertThat(eventCaptor.getValue().getAggregateId()).isEqualTo(JOB_ID);
    assertThat(eventCaptor.getValue().getEventType())
        .isEqualTo(RequestAccountDeletionService.EVENT_TYPE);
    assertThat(eventCaptor.getValue().getPayload())
        .contains(JOB_ID.toString(), USER_ID.toString(), REQUESTED_AT.toString())
        .doesNotContain(IDENTITY.issuer(), IDENTITY.subject());
    verify(cacheInvalidator).invalidate(IDENTITY);
  }

  @Test
  void returnsExistingJobForDeletingUserWithoutWritingDuplicates() {
    User user = activeUser();
    user.markDeleting();
    AccountDeletionJob existingJob = persistedJob();
    given(
            userRepository.findByAuth0IssuerAndAuth0SubForUpdate(
                IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.of(user));
    given(
            jobRepository.findFirstByUserIdAndStatusInOrderByRequestedAtDesc(
                org.mockito.ArgumentMatchers.eq(USER_ID), org.mockito.ArgumentMatchers.any()))
        .willReturn(Optional.of(existingJob));

    var response = service.request(IDENTITY);

    assertThat(response.deletionJobId()).isEqualTo(JOB_ID);
    assertThat(user.getStatus()).isEqualTo(UserStatus.DELETING);
    verify(jobRepository, never()).saveAndFlush(org.mockito.ArgumentMatchers.any());
    verify(outboxRepository, never()).save(org.mockito.ArgumentMatchers.any());
    verify(cacheInvalidator).invalidate(IDENTITY);
  }

  @Test
  void rejectsMissingUserWithoutWritingDeletionRecords() {
    given(
            userRepository.findByAuth0IssuerAndAuth0SubForUpdate(
                IDENTITY.issuer(), IDENTITY.subject()))
        .willReturn(Optional.empty());

    assertThatThrownBy(() -> service.request(IDENTITY)).isInstanceOf(UserNotFoundException.class);

    verify(jobRepository, never()).saveAndFlush(org.mockito.ArgumentMatchers.any());
    verify(outboxRepository, never()).save(org.mockito.ArgumentMatchers.any());
    verify(cacheInvalidator, never()).invalidate(IDENTITY);
  }

  private static User activeUser() {
    User user = new User(IDENTITY.issuer(), IDENTITY.subject(), "alice@example.com", "Alice");
    ReflectionTestUtils.setField(user, "id", USER_ID);
    return user;
  }

  private static AccountDeletionJob persistedJob() {
    AccountDeletionJob job = mock(AccountDeletionJob.class);
    given(job.getId()).willReturn(JOB_ID);
    given(job.getStatus()).willReturn(AccountDeletionJobStatus.PENDING);
    given(job.getRequestedAt()).willReturn(REQUESTED_AT);
    return job;
  }
}
