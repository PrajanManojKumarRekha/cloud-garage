package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.api.dto.ProjectAccessResponse;
import com.garage.projectservice.canaccessproject.service.CanAccessProjectService;
import com.garage.projectservice.config.InternalAccessConfig;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(InternalCanAccessProjectController.class)
@Import(InternalAccessConfig.class)
@TestPropertySource(properties = "garage.internal.secret=integration-test-secret")
class InternalCanAccessProjectControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID USER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final String SECRET = "integration-test-secret";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private CanAccessProjectService canAccessProjectService;

  @Test
  void requiresInternalSecret() {
    assertThat(
            mvc.get()
                .uri("/internal/v1/projects/{projectId}/can-access", PROJECT_ID)
                .queryParam("userId", USER_ID.toString()))
        .hasStatus(HttpStatus.UNAUTHORIZED);
  }

  @Test
  void returnsOwnershipDecision() {
    given(canAccessProjectService.canAccess(PROJECT_ID, USER_ID))
        .willReturn(new ProjectAccessResponse(true));

    assertThat(
            mvc.get()
                .uri("/internal/v1/projects/{projectId}/can-access", PROJECT_ID)
                .queryParam("userId", USER_ID.toString())
                .header("X-Internal-Secret", SECRET))
        .hasStatusOk()
        .bodyJson()
        .satisfies(body -> assertThat(body).extractingPath("$.canAccess").isEqualTo(true));

    verify(canAccessProjectService).canAccess(PROJECT_ID, USER_ID);
  }
}
