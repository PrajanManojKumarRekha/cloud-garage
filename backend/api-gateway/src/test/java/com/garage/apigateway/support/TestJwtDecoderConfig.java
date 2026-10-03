package com.garage.apigateway.support;

import java.time.Instant;
import java.util.List;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.security.oauth2.jwt.BadJwtException;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.ReactiveJwtDecoder;
import reactor.core.publisher.Mono;

@TestConfiguration(proxyBeanMethods = false)
public class TestJwtDecoderConfig {

  public static final String VALID_TOKEN = "gateway-test-token";
  public static final String USER_ID = "123e4567-e89b-12d3-a456-426614174000";

  @Bean
  @Primary
  ReactiveJwtDecoder testJwtDecoder() {
    return token -> {
      if (!VALID_TOKEN.equals(token)) {
        return Mono.error(new BadJwtException("Invalid test token"));
      }

      Instant issuedAt = Instant.now();
      Jwt jwt =
          Jwt.withTokenValue(token)
              .header("alg", "none")
              .subject(USER_ID)
              .issuer("https://issuer.example/")
              .audience(List.of("garage-api"))
              .issuedAt(issuedAt)
              .expiresAt(issuedAt.plusSeconds(300))
              .build();
      return Mono.just(jwt);
    };
  }
}
