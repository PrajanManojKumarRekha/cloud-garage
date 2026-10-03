package com.garage.apigateway.filter;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.core.Ordered;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

/** Forwards identity only from a JWT that has already been validated by Spring Security. */
@Component
public class UserIdHeaderFilter implements GlobalFilter, Ordered {

  public static final String USER_ID_HEADER = "X-User-Id";

  private final String overrideUserId;

  public UserIdHeaderFilter(@Value("${garage.identity.override-user-id:}") String overrideUserId) {
    this.overrideUserId = overrideUserId;
  }

  @Override
  public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
    return exchange
        .getPrincipal()
        .filter(JwtAuthenticationToken.class::isInstance)
        .cast(JwtAuthenticationToken.class)
        .map(authentication -> resolveUserId(authentication.getToken().getSubject()))
        .filter(userId -> userId != null && !userId.isBlank())
        .defaultIfEmpty("")
        .flatMap(userId -> forward(exchange, chain, userId));
  }

  private String resolveUserId(String authenticatedUserId) {
    return overrideUserId.isBlank() ? authenticatedUserId : overrideUserId;
  }

  private Mono<Void> forward(
      ServerWebExchange exchange, GatewayFilterChain chain, String authenticatedUserId) {
    ServerHttpRequest request =
        exchange
            .getRequest()
            .mutate()
            .headers(
                headers -> {
                  headers.remove(USER_ID_HEADER);
                  if (!authenticatedUserId.isEmpty()) {
                    headers.set(USER_ID_HEADER, authenticatedUserId);
                  }
                })
            .build();

    return chain.filter(exchange.mutate().request(request).build());
  }

  @Override
  public int getOrder() {
    return Ordered.HIGHEST_PRECEDENCE + 1;
  }
}
