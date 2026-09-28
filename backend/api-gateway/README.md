# Garage API Gateway

Spring Cloud Gateway (WebFlux) service that is the single public entry point for Garage's
backend services. It performs routing only — no business logic.

## Requirements

- Java 21
- Docker for container verification

Maven is provided by the wrapper.

## Architecture

The gateway routes purely by static, declarative config — it never decides which backend to call
based on request content. Each backend service owns exactly one file under
`src/main/resources/routes/`. For the MVP, each route file must also be explicitly listed under
`spring.config.import` in `application.yml`. Adding or removing a service therefore requires
adding or removing its route file and the corresponding import entry. See
`src/main/resources/routes/README.md`.

Every request passes through a global `RequestIdFilter`, which stamps a fresh `X-Request-Id` on
both the forwarded request and the response, and logs route ID, method, path, status and
duration. A client-supplied `X-Request-Id` is always replaced, never trusted. Unmatched paths are
rejected before any filter runs, so they do not appear in the access log.

Reads are retried twice on 5xx with exponential backoff; writes are never retried, to avoid
duplicate resources. The rate limiter runs outside the retry, so a client is charged one token
per request no matter how many attempts the gateway makes. Transport failures reaching an
upstream (`IOException`, `TimeoutException`) are translated into an RFC 9457 `503` problem
detail that does not disclose internal service URIs.


CORS and Redis-backed rate limiting are implemented at the API Gateway. Rate-limit state is stored in Redis so gateway replicas share consistent token-bucket state.
Authentication token validation remains scoped to a separate ticket.

```text
Frontend request
  -> CORS policy
  -> route match              (routes/<service>.yml)
  -> RequestIdFilter          (correlation id, access log)
  -> RequestRateLimiter       (Redis token bucket, per client)
  -> Retry                    (GET only, 2 retries, 50ms-500ms backoff)
  -> backend service
       transport failure      -> 503 problem detail
```



## Configuration

Select a profile externally:

```powershell
$env:SPRING_PROFILES_ACTIVE = 'dev'
.\mvnw.cmd spring-boot:run
```

Each route file resolves its target `uri` from an environment variable with an in-cluster default,
for example `PROJECT_SERVICE_URI` (defaults to `http://project-service:8080`).

## Build and quality checks

From this directory:

```powershell
.\mvnw.cmd spotless:apply
.\mvnw.cmd clean verify
```

## Health

Actuator exposes `/actuator/health`, `/actuator/health/liveness`, `/actuator/health/readiness`,
and `/actuator/gateway` (route inspection) — never expose `/actuator/gateway` outside trusted
networks in production, since it reveals internal service URIs.
