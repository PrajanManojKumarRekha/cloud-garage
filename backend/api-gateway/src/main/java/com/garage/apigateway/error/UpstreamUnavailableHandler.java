package com.garage.apigateway.error;

import java.net.ConnectException;
import java.net.UnknownHostException;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeoutException;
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
    exchange.getResponse().setStatusCode(HttpStatus.SERVICE_UNAVAILABLE);
    exchange.getResponse().getHeaders().setContentType(MediaType.APPLICATION_PROBLEM_JSON);
    DataBuffer body = exchange.getResponse().bufferFactory().wrap(PROBLEM_BODY);
    return exchange.getResponse().writeWith(Mono.just(body));
  }

  private static boolean isUpstreamUnreachable(Throwable throwable) {
    Throwable cause = throwable;
    while (cause != null) {
      if (cause instanceof ConnectException
          || cause instanceof UnknownHostException
          || cause instanceof TimeoutException) {
        return true;
      }
      cause = cause.getCause() == cause ? null : cause.getCause();
    }
    return false;
  }
}
