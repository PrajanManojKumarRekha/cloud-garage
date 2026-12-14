package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.userservice.domain.model.User;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import com.garage.userservice.support.RedisCacheTestContainers;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.annotation.DirtiesContext;

@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_CLASS)
@SpringBootTest(
    properties = {
      "JWT_ISSUER_URI=https://issuer.example/",
      "JWT_AUDIENCE=garage-api",
      "spring.security.oauth2.resourceserver.jwt.jwk-set-uri=https://issuer.example/.well-known/jwks.json"
    })
class IdentityCacheRedisFailureIT extends RedisCacheTestContainers {

  private static final AuthenticatedIdentity IDENTITY =
      new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|redis-fallback");

  @Autowired private IdentityCacheService cacheService;
  @Autowired private UserRepository repository;

  @Test
  void resolutionFallsBackToPostgresWhenRedisIsStopped() {
    repository.saveAndFlush(
        new User(IDENTITY.issuer(), IDENTITY.subject(), "fallback@example.com", "Fallback"));

    REDIS.stop();
    try {
      assertThat(cacheService.load(IDENTITY).email()).isEqualTo("fallback@example.com");
    } finally {
      REDIS.start();
    }
  }
}
