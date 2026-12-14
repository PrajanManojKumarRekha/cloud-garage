package com.garage.apigateway.filter;

import com.garage.apigateway.metrics.GatewayIdentityMetrics;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.gateway.filter.GatewayFilter;
import org.springframework.cloud.gateway.filter.factory.AbstractGatewayFilterFactory;
import org.springframework.core.io.buffer.DataBuffer;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

/** Resolves a verified external identity to the Garage UUID required by Project Service. */
@Component
public class ResolveUserIdentityGatewayFilterFactory extends AbstractGatewayFilterFactory<Object> {

  private static final byte[] UNAUTHORIZED_BODY =
      ("{\"code\":\"UNAUTHORIZED\",\"message\":\"Authentication is required\"}")
          .getBytes(StandardCharsets.UTF_8);

  private static final byte[] PROFILE_CLAIMS_REQUIRED_BODY =
      ("{\"code\":\"PROFILE_CLAIMS_REQUIRED\","
              + "\"message\":\"Verified profile claims are required to create a Garage account\"}")
          .getBytes(StandardCharsets.UTF_8);

  private static final byte[] ACCOUNT_DELETION_IN_PROGRESS_BODY =
      ("{\"code\":\"ACCOUNT_DELETION_IN_PROGRESS\","
              + "\"message\":\"Account deletion is already in progress\"}")
          .getBytes(StandardCharsets.UTF_8);

  private static final byte[] SERVICE_UNAVAILABLE_BODY =
      ("{\"code\":\"SERVICE_UNAVAILABLE\","
              + "\"message\":\"User identity resolution is temporarily unavailable\"}")
          .getBytes(StandardCharsets.UTF_8);

  private final WebClient userServiceClient;
  private final Duration resolutionTimeout;
  private final GatewayIdentityMetrics identityMetrics;

  public ResolveUserIdentityGatewayFilterFactory(
      @Value("${USER_SERVICE_URI:http://user-service:8080}") String userServiceUri,
      @Value("${garage.identity.resolution-timeout:2s}") Duration resolutionTimeout,
      GatewayIdentityMetrics identityMetrics) {
    super(Object.class);
    this.userServiceClient = WebClient.builder().baseUrl(userServiceUri).build();
    this.resolutionTimeout = resolutionTimeout;
    this.identityMetrics = identityMetrics;
  }

  @Override
  public GatewayFilter apply(Object config) {
    return (exchange, chain) ->
        resolveUserId(exchange)
            .flatMap(userId -> chain.filter(withResolvedUserId(exchange, userId)))
            .onErrorResume(
                ProvisioningUnauthorizedException.class,
                ignored -> writeError(exchange, HttpStatus.UNAUTHORIZED, UNAUTHORIZED_BODY))
            .onErrorResume(
                ProfileClaimsRequiredException.class,
                ignored ->
                    writeError(
                        exchange, HttpStatus.UNPROCESSABLE_ENTITY, PROFILE_CLAIMS_REQUIRED_BODY))
            .onErrorResume(
                AccountDeletionInProgressException.class,
                ignored ->
                    writeError(exchange, HttpStatus.CONFLICT, ACCOUNT_DELETION_IN_PROGRESS_BODY))
            .onErrorResume(
                IdentityServiceUnavailableException.class,
                ignored ->
                    writeError(exchange, HttpStatus.SERVICE_UNAVAILABLE, SERVICE_UNAVAILABLE_BODY));
  }

  private Mono<UUID> resolveUserId(ServerWebExchange exchange) {
    String bearerToken = exchange.getRequest().getHeaders().getFirst(HttpHeaders.AUTHORIZATION);

    Mono<UUID> resolution =
        userServiceClient
            .put()
            .uri("/api/v1/users/me")
            .header(HttpHeaders.AUTHORIZATION, bearerToken)
            .exchangeToMono(
                response -> {
                  if (response.statusCode().is2xxSuccessful()) {
                    return response
                        .bodyToMono(UserResponse.class)
                        .flatMap(
                            user ->
                                "DELETING".equals(user.status())
                                    ? Mono.error(new AccountDeletionInProgressException())
                                    : Mono.justOrEmpty(user.garageUserId()))
                        .filter(id -> id != null)
                        .switchIfEmpty(Mono.error(new IdentityServiceUnavailableException()));
                  }
                  if (response.statusCode().value() == HttpStatus.UNAUTHORIZED.value()) {
                    return response
                        .releaseBody()
                        .then(Mono.error(new ProvisioningUnauthorizedException()));
                  }
                  if (response.statusCode().value() == HttpStatus.UNPROCESSABLE_ENTITY.value()) {
                    return response
                        .releaseBody()
                        .then(Mono.error(new ProfileClaimsRequiredException()));
                  }
                  if (response.statusCode().value() == HttpStatus.CONFLICT.value()) {
                    return response
                        .releaseBody()
                        .then(Mono.error(new AccountDeletionInProgressException()));
                  }
                  return response
                      .releaseBody()
                      .then(Mono.error(new IdentityServiceUnavailableException()));
                })
            .timeout(resolutionTimeout)
            .onErrorMap(
                throwable ->
                    throwable instanceof ProvisioningUnauthorizedException
                            || throwable instanceof ProfileClaimsRequiredException
                            || throwable instanceof AccountDeletionInProgressException
                        ? throwable
                        : new IdentityServiceUnavailableException(throwable));

    return identityMetrics.recordIdentityResolution(resolution);
  }

  private static ServerWebExchange withResolvedUserId(
      ServerWebExchange exchange, UUID resolvedUserId) {
    var request =
        exchange
            .getRequest()
            .mutate()
            .headers(
                headers -> {
                  headers.remove(UserIdHeaderFilter.USER_ID_HEADER);
                  headers.set(UserIdHeaderFilter.USER_ID_HEADER, resolvedUserId.toString());
                })
            .build();
    return exchange.mutate().request(request).build();
  }

  private static Mono<Void> writeError(
      ServerWebExchange exchange, HttpStatus status, byte[] responseBody) {
    exchange.getResponse().setStatusCode(status);
    exchange.getResponse().getHeaders().setContentType(MediaType.APPLICATION_JSON);
    DataBuffer body = exchange.getResponse().bufferFactory().wrap(responseBody);
    return exchange.getResponse().writeWith(Mono.just(body));
  }

  private record UserResponse(UUID id, String email, String displayName, String status) {

    private UUID garageUserId() {
      return id;
    }
  }

  private static final class AccountDeletionInProgressException extends RuntimeException {

    private AccountDeletionInProgressException() {
      super("Account deletion is already in progress");
    }
  }

  private static final class ProvisioningUnauthorizedException extends RuntimeException {

    private ProvisioningUnauthorizedException() {
      super("User Service rejected the bearer token");
    }
  }

  private static final class ProfileClaimsRequiredException extends RuntimeException {

    private ProfileClaimsRequiredException() {
      super("Verified profile claims are required");
    }
  }

  private static final class IdentityServiceUnavailableException extends RuntimeException {

    private IdentityServiceUnavailableException() {}

    private IdentityServiceUnavailableException(Throwable cause) {
      super(cause);
    }
  }
}
