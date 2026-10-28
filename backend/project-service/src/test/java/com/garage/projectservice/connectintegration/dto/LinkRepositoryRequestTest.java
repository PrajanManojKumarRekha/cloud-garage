package com.garage.projectservice.connectintegration.dto;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class LinkRepositoryRequestTest {

  private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

  @ParameterizedTest
  @ValueSource(strings = {"octocat/hello-world", "my-team/.github", "work_space/repo.name"})
  void acceptsOwnerSlashRepository(String fullName) {
    assertTrue(validator.validate(new LinkRepositoryRequest(fullName)).isEmpty());
  }

  @ParameterizedTest
  @ValueSource(
      strings = {
        "",
        "no-slash",
        "a/b/c",
        "../secrets",
        "owner/..",
        "owner/repo?x=1",
        "owner /repo"
      })
  void rejectsAnythingElse(String fullName) {
    assertFalse(validator.validate(new LinkRepositoryRequest(fullName)).isEmpty());
  }

  @Test
  void splitsOwnerAndRepository() {
    LinkRepositoryRequest request = new LinkRepositoryRequest("octocat/hello-world");

    assertEquals("octocat", request.owner());
    assertEquals("hello-world", request.repo());
  }
}
