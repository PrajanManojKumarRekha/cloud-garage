package com.garage.repositoryintegrationservice.domain.model;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.Test;

class SourceControlProviderTest {

  @Test
  void convertsBetweenUrlValueAndEnum() {
    assertThat(SourceControlProvider.fromValue("github")).isEqualTo(SourceControlProvider.GITHUB);
    assertThat(SourceControlProvider.BITBUCKET.toValue()).isEqualTo("bitbucket");
  }

  @Test
  void rejectsUnsupportedProvider() {
    assertThatThrownBy(() -> SourceControlProvider.fromValue("gitlab"))
        .isInstanceOf(IllegalArgumentException.class);
  }
}
