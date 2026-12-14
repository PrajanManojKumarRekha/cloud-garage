package com.garage.apigateway.error;

import com.garage.apigateway.filter.RequestIdFilter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeoutException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.annotation.Order;
import org.springframework.core.io.buffer.DataBuffer;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import org.springframework.web.server.WebExceptionHandler;
import reactor.core.publisher.Mono;

@Component
@Order(-2)
public class UpstreamUnavailableHandler implements WebExceptionHandler {

  private static final Logger log = LoggerFactory.getLogger(UpstreamUnavailableHandler.class);

  private static final byte[] PROBLEM_BODY =
      ("{\"type\":\"about:blank\","
              + "\"title\":\"Service unavailable\","
              + "\"status\":503,"
              + "\"detail\":\"The upstream service is temporarily unavailable\"}")
          .getBytes(StandardCharsets.UTF_8);

  @Override
  public Mono<Void> handle(ServerWebExchange exchange, Throwable throwable) {
    if (!isUpstreamUnreachable(throwable) || exchange.getResponse().isCommitted()) {
      return Mono.error(throwable);
    }

    String requestId =
        exchange.getResponse().getHeaders().getFirst(RequestIdFilter.REQUEST_ID_HEADER);

    // Log safe request context without exposing headers, bodies, or exception messages.
    log.warn(
        "upstreamFailure requestId={} method={} path={} errorType={}",
        requestId == null ? "unknown" : requestId,
        exchange.getRequest().getMethod(),
        exchange.getRequest().getPath().value(),
        throwable.getClass().getSimpleName());

    exchange.getResponse().setStatusCode(HttpStatus.SERVICE_UNAVAILABLE);
    exchange.getResponse().getHeaders().setContentType(MediaType.APPLICATION_PROBLEM_JSON);
    DataBuffer body = exchange.getResponse().bufferFactory().wrap(PROBLEM_BODY);
    return exchange.getResponse().writeWith(Mono.just(body));
  }

  private static boolean isUpstreamUnreachable(Throwable throwable) {
    Throwable cause = throwable;
    while (cause != null) {
      if (cause instanceof IOException || cause instanceof TimeoutException) {
        return true;
      }
      cause = cause.getCause() == cause ? null : cause.getCause();
    }
    return false;
  }
}
