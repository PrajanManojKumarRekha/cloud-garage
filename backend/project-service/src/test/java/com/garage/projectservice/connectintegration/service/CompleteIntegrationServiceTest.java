package com.garage.projectservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.IntegrationResponse;
import com.garage.projectservice.connectintegration.dto.CallbackRequest;
import com.garage.projectservice.connectintegration.repository.OAuthStateRepository;
import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import com.garage.projectservice.domain.model.OAuthState;
import com.garage.projectservice.integrations.credentials.CredentialStore;
import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class CompleteIntegrationServiceTest {

  private final UUID projectId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();
  private final CallbackRequest request = new CallbackRequest("code", "s");

  @Mock private ProjectAccessGuard projectAccess;
  @Mock private RepositoryProviders providers;
  @Mock private RepositoryProvider provider;
  @Mock private OAuthStateRepository states;
  @Mock private ProjectIntegrationRepository integrations;
  @Mock private CredentialStore credentials;
  @InjectMocks private CompleteIntegrationService service;

  @BeforeEach
  void setUp() {
    when(providers.get("github")).thenReturn(provider);
  }

  @Test
  void storesTokenAndActivatesIntegration() {
    OAuthState state = state(ownerId, Instant.now().plusSeconds(60));
    RepositoryCredential credential = new RepositoryCredential("github", "token", null, null);
    when(provider.name()).thenReturn("github");
    when(states.findById("s")).thenReturn(Optional.of(state));
    when(provider.exchangeCode("code")).thenReturn(credential);
    when(integrations.findByProjectIdAndIntegrationTypeAndProvider(
            projectId, "source_control", "github"))
        .thenReturn(Optional.empty());
    when(integrations.save(any())).thenAnswer(invocation -> invocation.getArgument(0));

    IntegrationResponse response = service.complete(projectId, ownerId, "github", request);

    assertThat(response.provider()).isEqualTo("github");
    assertThat(response.status()).isEqualTo("active");
    verify(states).delete(state);
    verify(credentials).save(any(), eq(credential));
  }

  @Test
  void rejectsAnUnknownState() {
    when(states.findById("s")).thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.complete(projectId, ownerId, "github", request))
        .isInstanceOf(InvalidRequestException.class);
    verifyNoInteractions(credentials, integrations);
  }

  @Test
  void rejectsAStateIssuedToAnotherUserWithoutConsumingIt() {
    when(provider.name()).thenReturn("github");
    when(states.findById("s"))
        .thenReturn(Optional.of(state(UUID.randomUUID(), Instant.now().plusSeconds(60))));

    assertThatThrownBy(() -> service.complete(projectId, ownerId, "github", request))
        .isInstanceOf(InvalidRequestException.class);
    verify(states, never()).delete(any());
    verify(provider, never()).exchangeCode(any());
    verifyNoInteractions(credentials);
  }

  @Test
  void rejectsAnExpiredState() {
    when(provider.name()).thenReturn("github");
    when(states.findById("s"))
        .thenReturn(Optional.of(state(ownerId, Instant.now().minusSeconds(1))));

    assertThatThrownBy(() -> service.complete(projectId, ownerId, "github", request))
        .isInstanceOf(InvalidRequestException.class);
    verify(provider, never()).exchangeCode(any());
    verifyNoInteractions(credentials);
  }

  private OAuthState state(UUID owner, Instant expiresAt) {
    return new OAuthState("s", projectId, owner, "github", expiresAt);
  }
}
