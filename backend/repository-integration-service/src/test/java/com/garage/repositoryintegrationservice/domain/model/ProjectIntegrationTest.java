package com.garage.repositoryintegrationservice.domain.model;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;
import org.junit.jupiter.api.Test;

class ProjectIntegrationTest {

  private final ProjectIntegration integration =
      new ProjectIntegration(UUID.randomUUID(), SourceControlProvider.GITHUB);

  @Test
  void startsActive() {
    assertThat(integration.isActive()).isTrue();
    assertThat(integration.getStatus()).isEqualTo(IntegrationStatus.ACTIVE);
  }

  @Test
  void canBeDeactivatedAndReactivated() {
    integration.deactivate();
    assertThat(integration.getStatus()).isEqualTo(IntegrationStatus.INACTIVE);
    assertThat(integration.isActive()).isFalse();

    integration.activate();
    assertThat(integration.isActive()).isTrue();
  }
}
