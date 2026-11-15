package com.garage.repositoryintegrationservice.integrations.credentials;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;

import org.junit.jupiter.api.Test;

class RepositoryCredentialTest {

  @Test
  void neverPrintsTokens() {
    var credential = new RepositoryCredential("github", "secret-access", "secret-refresh", null);

    assertThat(credential.toString())
        .contains("github")
        .doesNotContain("secret-access")
        .doesNotContain("secret-refresh");
  }

  @Test
  void rejectsBlankAccessToken() {
    assertThatIllegalArgumentException()
        .isThrownBy(() -> new RepositoryCredential("github", " ", null, null));
  }
}
