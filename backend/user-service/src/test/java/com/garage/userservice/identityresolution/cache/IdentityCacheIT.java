package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.clearInvocations;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

import com.garage.userservice.accountdeletion.service.RequestAccountDeletionService;
import com.garage.userservice.domain.model.User;
import com.garage.userservice.domain.model.UserStatus;
import com.garage.userservice.identityresolution.service.IdentityResolutionService;
import com.garage.userservice.repository.UserRepository;
import com.garage.userservice.shared.exceptions.AccountDeletionInProgressException;
import com.garage.userservice.shared.exceptions.UserNotFoundException;
import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import com.garage.userservice.support.RedisCacheTestContainers;
import com.garage.userservice.updateuser.dto.UpdateUserRequest;
import com.garage.userservice.updateuser.service.UpdateUserService;
import java.util.Set;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;

@SpringBootTest(
    properties = {
      "JWT_ISSUER_URI=https://issuer.example/",
      "JWT_AUDIENCE=garage-api",
      "spring.security.oauth2.resourceserver.jwt.jwk-set-uri=https://issuer.example/.well-known/jwks.json",
      "spring.cache.redis.time-to-live=30s"
    })
class IdentityCacheIT extends RedisCacheTestContainers {

  private static final AuthenticatedIdentity IDENTITY =
      new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");

  @Autowired private IdentityResolutionService resolutionService;
  @Autowired private UpdateUserService updateUserService;
  @Autowired private RequestAccountDeletionService deletionService;
  @Autowired private StringRedisTemplate redis;
  @Autowired private JdbcTemplate jdbcTemplate;

  @MockitoSpyBean private UserRepository repository;

  @BeforeEach
  void cleanState() {
    redis.execute(
        connection -> {
          connection.serverCommands().flushAll();
          return null;
        },
        true);
    jdbcTemplate.execute("truncate table users cascade");
    clearInvocations(repository);
  }

  @Test
  void secondResolutionUsesCacheAndStoresHashedKeyWithTtl() {
    persistActiveUser();
    clearInvocations(repository);

    var first = resolutionService.resolve(IDENTITY);
    var second = resolutionService.resolve(IDENTITY);

    assertThat(second).isEqualTo(first);
    verify(repository, times(1))
        .findByAuth0IssuerAndAuth0Sub(IDENTITY.issuer(), IDENTITY.subject());

    Set<String> keys = redis.keys("user-service:user-identity::*");
    assertThat(keys).hasSize(1);
    String key = keys.iterator().next();
    assertThat(key).doesNotContain(IDENTITY.issuer(), IDENTITY.subject());
    Long ttl = redis.getExpire(key, TimeUnit.SECONDS);
    assertThat(ttl).isPositive().isLessThanOrEqualTo(30);
  }

  @Test
  void profileUpdateInvalidatesCachedResponse() {
    persistActiveUser();
    assertThat(resolutionService.resolve(IDENTITY).displayName()).isEqualTo("Alice");

    updateUserService.update(IDENTITY, new UpdateUserRequest("Alice Cooper"));

    assertThat(redis.keys("user-service:user-identity::*")).isEmpty();
    assertThat(resolutionService.resolve(IDENTITY).displayName()).isEqualTo("Alice Cooper");
  }

  @Test
  void deletionInvalidatesActiveResponseAndCachesDeletingStatus() {
    persistActiveUser();
    assertThat(resolutionService.resolveActive(IDENTITY).status()).isEqualTo(UserStatus.ACTIVE);

    deletionService.request(IDENTITY);

    assertThat(redis.keys("user-service:user-identity::*")).isEmpty();
    assertThatThrownBy(() -> resolutionService.resolveActive(IDENTITY))
        .isInstanceOf(AccountDeletionInProgressException.class);
    assertThat(resolutionService.resolve(IDENTITY).status()).isEqualTo(UserStatus.DELETING);
  }

  @Test
  void missingUsersAreNotCached() {
    assertThatThrownBy(() -> resolutionService.resolve(IDENTITY))
        .isInstanceOf(UserNotFoundException.class);
    assertThatThrownBy(() -> resolutionService.resolve(IDENTITY))
        .isInstanceOf(UserNotFoundException.class);

    verify(repository, times(2))
        .findByAuth0IssuerAndAuth0Sub(IDENTITY.issuer(), IDENTITY.subject());
    assertThat(redis.keys("user-service:user-identity::*")).isEmpty();
  }

  private User persistActiveUser() {
    return repository.saveAndFlush(
        new User(IDENTITY.issuer(), IDENTITY.subject(), "alice@example.com", "Alice"));
  }
}
