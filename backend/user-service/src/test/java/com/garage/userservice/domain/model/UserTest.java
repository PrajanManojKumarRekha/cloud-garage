package com.garage.userservice.domain.model;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;

class UserTest {

  @Test
  void startsActive() {
    User user = new User("https://issuer.example/", "auth0|alice", "alice@example.com", "Alice");

    assertThat(user.getStatus()).isEqualTo(UserStatus.ACTIVE);
  }

  @Test
  void transitionsToDeleting() {
    User user = new User("https://issuer.example/", "auth0|alice", "alice@example.com", "Alice");

    user.markDeleting();

    assertThat(user.getStatus()).isEqualTo(UserStatus.DELETING);
  }
}
