package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.verifyNoInteractions;

import com.garage.projectservice.config.InternalAccessProperties;
import com.garage.projectservice.repositoryfiles.service.RepositoryFilesService;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/** With no secret configured (the default), /internal is switched off for everyone. */
@WebMvcTest(InternalRepositoryFilesController.class)
class InternalAccessNotConfiguredWebMvcTest {

  private static final String BASE =
      "/internal/v1/projects/"
          + UUID.randomUUID()
          + "/repositories/"
          + UUID.randomUUID()
          + "/files";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private RepositoryFilesService service;

  @Test
  void refusesEveryRequestEvenOneThatSendsASecret() {
    assertThat(mvc.get().uri(BASE).header("X-User-Id", UUID.randomUUID().toString()))
        .hasStatus(HttpStatus.SERVICE_UNAVAILABLE);
    assertThat(
            mvc.get()
                .uri(BASE)
                .header("X-User-Id", UUID.randomUUID().toString())
                .header("X-Internal-Secret", ""))
        .hasStatus(HttpStatus.SERVICE_UNAVAILABLE);
    assertThat(
            mvc.get()
                .uri(BASE)
                .header("X-User-Id", UUID.randomUUID().toString())
                .header("X-Internal-Secret", "anything"))
        .hasStatus(HttpStatus.SERVICE_UNAVAILABLE);
    verifyNoInteractions(service);
  }

  @Test
  void theSecretNeverAppearsWhenThePropertiesArePrinted() {
    assertThat(new InternalAccessProperties("hunter2").toString()).doesNotContain("hunter2");
    assertThat(new InternalAccessProperties("").toString()).contains("unset");
  }
}
