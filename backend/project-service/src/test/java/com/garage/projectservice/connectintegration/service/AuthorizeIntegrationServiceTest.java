package com.garage.projectservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.AuthorizationUrlResponse;
import com.garage.projectservice.connectintegration.repository.OAuthStateRepository;
import com.garage.projectservice.domain.model.OAuthState;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.net.URI;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class AuthorizeIntegrationServiceTest {

  private final UUID projectId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();

  @Mock private ProjectAccessGuard projectAccess;
  @Mock private RepositoryProviders providers;
  @Mock private RepositoryProvider provider;
  @Mock private OAuthStateRepository states;
  @InjectMocks private AuthorizeIntegrationService service;

  @Test
  void savesStateForThisUserAndReturnsProviderUrl() {
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
    when(provider.authorizationUrl(anyString()))
        .thenReturn(URI.create("https://github.com/login/oauth/authorize?state=x"));

    AuthorizationUrlResponse response = service.authorize(projectId, ownerId, "github");

    ArgumentCaptor<OAuthState> saved = ArgumentCaptor.forClass(OAuthState.class);
    verify(states).save(saved.capture());
    assertThat(saved.getValue().matches(projectId, ownerId, "github")).isTrue();
    assertThat(saved.getValue().getState()).hasSizeGreaterThanOrEqualTo(43);
    assertThat(saved.getValue().isExpired(Instant.now())).isFalse();
    verify(states).deleteByExpiresAtBefore(any());
    assertThat(response.authorizationUrl()).startsWith("https://github.com/");
  }

  @Test
  void rejectsAProjectTheUserDoesNotOwn() {
    doThrow(new ProjectNotFoundException(projectId))
        .when(projectAccess)
        .requireOwned(projectId, ownerId);

    assertThatThrownBy(() -> service.authorize(projectId, ownerId, "github"))
        .isInstanceOf(ProjectNotFoundException.class);
    verifyNoInteractions(states, providers);
  }
}
