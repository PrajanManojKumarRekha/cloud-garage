package com.garage.repositoryintegrationservice.config;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/** With no secret configured (the default), /internal is switched off for everyone. */
@WebMvcTest(InternalAccessProbeController.class)
class InternalAccessNotConfiguredWebMvcTest {

  @Autowired private MockMvcTester mvc;

  @Test
  void refusesEveryRequestEvenOneThatSendsASecret() {
    for (String sent : new String[] {null, "", "anything"}) {
      var request = mvc.get().uri("/internal/v1/probe");
      if (sent != null) {
        request = request.header("X-Internal-Secret", sent);
      }
      // The Diagnosis Service reads this title to tell "not configured" from "service down".
      assertThat(request)
          .as(String.valueOf(sent))
          .hasStatus(HttpStatus.SERVICE_UNAVAILABLE)
          .bodyJson()
          .extractingPath("$.title")
          .isEqualTo("Internal access refused");
    }
  }

  @Test
  void stillServesPathsOutsideInternal() {
    assertThat(mvc.get().uri("/api/v1/probe")).hasStatusOk();
  }

  @Test
  void theSecretNeverAppearsWhenThePropertiesArePrinted() {
    assertThat(new InternalAccessProperties("hunter2").toString()).doesNotContain("hunter2");
    assertThat(new InternalAccessProperties("").toString()).contains("unset");
    assertThat(new InternalAccessProperties(null).toString()).contains("unset");
  }
}
