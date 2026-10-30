package com.garage.projectservice.connectintegration.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.garage.projectservice.connectintegration.repository.ProjectIntegrationRepository;
import com.garage.projectservice.domain.model.ProjectIntegration;
import com.garage.projectservice.integrations.credentials.CredentialStore;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import com.garage.projectservice.shared.exceptions.IntegrationNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class DisconnectIntegrationServiceTest {

  private final UUID projectId = UUID.randomUUID();
  private final UUID ownerId = UUID.randomUUID();
  private final UUID integrationId = UUID.randomUUID();

  @Mock private ProjectAccessGuard projectAccess;
  @Mock private RepositoryProviders providers;
  @Mock private RepositoryProvider provider;
  @Mock private ProjectIntegrationRepository integrations;
  @Mock private CredentialStore credentials;
  @InjectMocks private DisconnectIntegrationService service;

  @BeforeEach
  void setUp() {
    when(providers.get("github")).thenReturn(provider);
    when(provider.name()).thenReturn("github");
  }

  @Test
  void deletesTheTokenAndMarksTheIntegrationInactive() {
    ProjectIntegration integration =
        new ProjectIntegration(projectId, "source_control", "github", null, "active");
    ReflectionTestUtils.setField(integration, "integrationId", integrationId);
    when(integrations.findByProjectIdAndIntegrationTypeAndProvider(
            projectId, "source_control", "github"))
        .thenReturn(Optional.of(integration));

    service.disconnect(projectId, ownerId, "github");

    verify(credentials).delete(integrationId);
    assertThat(integration.getStatus()).isEqualTo("inactive");
    verify(integrations).save(integration);
  }

  @Test
  void rejectsAnUnknownIntegration() {
    when(integrations.findByProjectIdAndIntegrationTypeAndProvider(
            projectId, "source_control", "github"))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.disconnect(projectId, ownerId, "github"))
        .isInstanceOf(IntegrationNotFoundException.class);
    verifyNoInteractions(credentials);
  }
}
