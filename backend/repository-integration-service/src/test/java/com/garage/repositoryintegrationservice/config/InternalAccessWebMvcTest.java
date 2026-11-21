package com.garage.repositoryintegrationservice.config;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/** With a secret configured, /internal needs that exact secret and nothing else is affected. */
@WebMvcTest(InternalAccessProbeController.class)
@TestPropertySource(properties = "garage.internal.secret=integration-test-secret")
class InternalAccessWebMvcTest {

  private static final String SECRET = "integration-test-secret";

  @Autowired private MockMvcTester mvc;

  @Test
  void letsARequestWithTheSecretThrough() {
    assertThat(mvc.get().uri("/internal/v1/probe").header("X-Internal-Secret", SECRET))
        .hasStatusOk()
        .hasBodyTextEqualTo("internal");
  }

  @Test
  void refusesARequestWithoutTheSecret() {
    assertThat(mvc.get().uri("/internal/v1/probe"))
        .hasStatus(HttpStatus.UNAUTHORIZED)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Internal access refused");
  }

  @Test
  void refusesAWrongOrNearlyRightSecret() {
    for (String wrong : new String[] {"", "wrong", SECRET + "x", SECRET.substring(1)}) {
      assertThat(mvc.get().uri("/internal/v1/probe").header("X-Internal-Secret", wrong))
          .as(wrong)
          .hasStatus(HttpStatus.UNAUTHORIZED);
    }
  }

  @Test
  void neverEchoesTheSecretInTheRefusal() {
    assertThat(mvc.get().uri("/internal/v1/probe").header("X-Internal-Secret", "wrong"))
        .hasStatus(HttpStatus.UNAUTHORIZED)
        .bodyText()
        .doesNotContain(SECRET)
        .doesNotContain("wrong");
  }

  @Test
  void leavesPathsOutsideInternalAlone() {
    assertThat(mvc.get().uri("/api/v1/probe")).hasStatusOk().hasBodyTextEqualTo("public");
  }
}
