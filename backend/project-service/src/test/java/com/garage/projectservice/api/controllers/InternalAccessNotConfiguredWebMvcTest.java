package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.verifyNoInteractions;

import com.garage.projectservice.canaccessproject.service.CanAccessProjectService;
import com.garage.projectservice.config.InternalAccessProperties;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/** With no secret configured (the default), /internal is switched off for everyone. */
@WebMvcTest(InternalCanAccessProjectController.class)
class InternalAccessNotConfiguredWebMvcTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID USER_ID = UUID.randomUUID();

  @Autowired private MockMvcTester mvc;

  @MockitoBean private CanAccessProjectService canAccessProjectService;

  @Test
  void refusesEveryRequestEvenOneThatSendsASecret() {
    assertThat(
            mvc.get()
                .uri("/internal/v1/projects/{projectId}/can-access", PROJECT_ID)
                .queryParam("userId", USER_ID.toString()))
        .hasStatus(HttpStatus.SERVICE_UNAVAILABLE);
    assertThat(
            mvc.get()
                .uri("/internal/v1/projects/{projectId}/can-access", PROJECT_ID)
                .queryParam("userId", USER_ID.toString())
                .header("X-Internal-Secret", ""))
        .hasStatus(HttpStatus.SERVICE_UNAVAILABLE);
    assertThat(
            mvc.get()
                .uri("/internal/v1/projects/{projectId}/can-access", PROJECT_ID)
                .queryParam("userId", USER_ID.toString())
                .header("X-Internal-Secret", "anything"))
        .hasStatus(HttpStatus.SERVICE_UNAVAILABLE);
    verifyNoInteractions(canAccessProjectService);
  }

  @Test
  void theSecretNeverAppearsWhenThePropertiesArePrinted() {
    assertThat(new InternalAccessProperties("hunter2").toString()).doesNotContain("hunter2");
    assertThat(new InternalAccessProperties("").toString()).contains("unset");
  }
}
