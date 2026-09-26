package com.garage.apigateway.filter;

import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.cloud.gateway.route.Route;
import org.springframework.cloud.gateway.support.ServerWebExchangeUtils;
import org.springframework.core.Ordered;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

@Component
public class RequestIdFilter implements GlobalFilter, Ordered {

  public static final String REQUEST_ID_HEADER = "X-Request-Id";

  private static final Logger log = LoggerFactory.getLogger(RequestIdFilter.class);

  @Override
  public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
    String requestId = UUID.randomUUID().toString();
    ServerHttpRequest request =
        exchange
            .getRequest()
            .mutate()
            .headers(headers -> headers.set(REQUEST_ID_HEADER, requestId))
            .build();
    exchange.getResponse().getHeaders().set(REQUEST_ID_HEADER, requestId);

    long startNanos = System.nanoTime();
    return chain
        .filter(exchange.mutate().request(request).build())
        .doFinally(signal -> logExchange(exchange, requestId, startNanos));
  }

  private void logExchange(ServerWebExchange exchange, String requestId, long startNanos) {
    Route route = exchange.getAttribute(ServerWebExchangeUtils.GATEWAY_ROUTE_ATTR);
    log.info(
        "requestId={} route={} method={} path={} status={} durationMs={}",
        requestId,
        route == null ? "unrouted" : route.getId(),
        exchange.getRequest().getMethod(),
        exchange.getRequest().getPath().value(),
        exchange.getResponse().getStatusCode(),
        (System.nanoTime() - startNanos) / 1_000_000);
  }

  @Override
  public int getOrder() {
    return Ordered.HIGHEST_PRECEDENCE;
  }
}
