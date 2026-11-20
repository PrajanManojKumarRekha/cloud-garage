package com.garage.repositoryintegrationservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.repositoryintegrationservice.api.dto.AuthorizationUrlResponse;
import com.garage.repositoryintegrationservice.connectintegration.service.AuthorizationStarter;
import com.garage.repositoryintegrationservice.connectintegration.service.IntegrationCompleter;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class IntegrationControllerTest {

  @Test
  void delegatesAuthorizationWithoutChangingThePublicContract() {
    UUID projectId = UUID.randomUUID();
    UUID userId = UUID.randomUUID();
    AuthorizationStarter starter =
        (project, user, provider) ->
            new AuthorizationUrlResponse(
                "https://github.com/login/oauth/authorize?state=test-state");
    IntegrationCompleter completion = (project, user, provider, request) -> null;
    IntegrationController controller = new IntegrationController(starter, completion);

    AuthorizationUrlResponse response = controller.authorize(projectId, "github", userId);

    assertThat(response.authorizationUrl())
        .isEqualTo("https://github.com/login/oauth/authorize?state=test-state");
  }
}
