package com.garage.apigateway.error;

import com.garage.apigateway.filter.RequestIdFilter;
import java.nio.charset.StandardCharsets;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.annotation.Order;
import org.springframework.core.io.buffer.DataBuffer;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.ErrorResponse;
import org.springframework.web.server.ServerWebExchange;
import org.springframework.web.server.WebExceptionHandler;
import reactor.core.publisher.Mono;

@Component
@Order(-1)
public class UnexpectedGatewayErrorHandler implements WebExceptionHandler {

  private static final Logger log = LoggerFactory.getLogger(UnexpectedGatewayErrorHandler.class);

  private static final byte[] PROBLEM_BODY =
      ("{\"type\":\"about:blank\","
              + "\"title\":\"Internal server error\","
              + "\"status\":500,"
              + "\"detail\":\"An unexpected gateway error occurred\"}")
          .getBytes(StandardCharsets.UTF_8);

  @Override
  public Mono<Void> handle(ServerWebExchange exchange, Throwable throwable) {
    // Preserve exceptions that Spring already maps to a client error such as 404.
    if (throwable instanceof ErrorResponse errorResponse
        && errorResponse.getStatusCode().is4xxClientError()) {
      return Mono.error(throwable);
    }

    if (exchange.getResponse().isCommitted()) {
      return Mono.error(throwable);
    }

    String requestId =
        exchange.getResponse().getHeaders().getFirst(RequestIdFilter.REQUEST_ID_HEADER);

    // Log safe failure context without exposing request data or exception messages.
    log.error(
        "gatewayFailure requestId={} method={} path={} errorType={}",
        requestId == null ? "unknown" : requestId,
        exchange.getRequest().getMethod(),
        exchange.getRequest().getPath().value(),
        throwable.getClass().getSimpleName());

    exchange.getResponse().setStatusCode(HttpStatus.INTERNAL_SERVER_ERROR);
    exchange.getResponse().getHeaders().setContentType(MediaType.APPLICATION_PROBLEM_JSON);
    DataBuffer body = exchange.getResponse().bufferFactory().wrap(PROBLEM_BODY);
    return exchange.getResponse().writeWith(Mono.just(body));
  }
}
