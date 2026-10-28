package com.garage.userservice.outbox.repository;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.userservice.outbox.model.OutboxEvent;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.transaction.annotation.Transactional;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.utility.DockerImageName;

@Testcontainers
@SpringBootTest(
    properties = {
      "JWT_ISSUER_URI=https://issuer.example/",
      "JWT_AUDIENCE=garage-api",
      "spring.security.oauth2.resourceserver.jwt.jwk-set-uri=https://issuer.example/.well-known/jwks.json"
    })
@Transactional
class OutboxEventRepositoryIT {

  @Container @ServiceConnection
  static final PostgreSQLContainer<?> POSTGRES =
      new PostgreSQLContainer<>(DockerImageName.parse("postgres:17-alpine"));

  @Autowired private OutboxEventRepository repository;

  @Test
  void claimsOnlyReadyUnpublishedEvent() {
    OutboxEvent ready = event();
    OutboxEvent futureRetry = event();
    futureRetry.recordAttempt();
    futureRetry.recordFailure("TemporaryFailure", Instant.now().plusSeconds(60));
    OutboxEvent published = event();
    published.recordAttempt();
    published.recordPublished(Instant.now());
    repository.saveAllAndFlush(java.util.List.of(ready, futureRetry, published));

    var claimed = repository.findNextReadyForPublishing(Instant.now());

    assertThat(claimed).containsSame(ready);
    assertThat(claimed.orElseThrow().getPayload()).isEqualTo("{\"schemaVersion\":1}");
  }

  private static OutboxEvent event() {
    return new OutboxEvent(
        "ACCOUNT_DELETION",
        UUID.randomUUID(),
        "garage.account.deletion.requested.v1",
        "{\"schemaVersion\":1}");
  }
}
