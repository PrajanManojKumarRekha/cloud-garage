# Garage API Gateway

Spring Cloud Gateway (WebFlux) service that is the single public entry point for Garage's
backend services. It performs routing only — no business logic.

## Requirements

- Java 21
- Docker for container verification

Maven is provided by the wrapper.

## Architecture

The gateway routes purely by static, declarative config — it never decides which backend to call
based on request content. All backend routes share one list in
`src/main/resources/routes/services.yml`, imported once by `application.yml`.
Add or remove services by editing that list. Do not define separate imported
route lists: Spring replaces lists from different configuration sources instead
of combining them, which can remove existing service routes. See
`src/main/resources/routes/README.md` for the explanation and Spring documentation.

Every request passes through a global `RequestIdFilter`, which stamps a fresh `X-Request-Id` on
both the forwarded request and the response, and logs route ID, method, path, status and
duration. A client-supplied `X-Request-Id` is always replaced, never trusted. Unmatched paths are
rejected before any filter runs, so they do not appear in the access log.

The gateway is also the authentication boundary. It validates standard Bearer JWTs, removes any
client-supplied `X-User-Id`, and forwards the validated JWT `sub` claim as `X-User-Id`. The subject
must be the Garage user UUID expected by the Project Service.

Reads are retried twice on 5xx with exponential backoff; writes are never retried, to avoid
duplicate resources. The rate limiter runs outside the retry, so a client is charged one token
per request no matter how many attempts the gateway makes. Transport failures reaching an
upstream (`IOException`, `TimeoutException`) are translated into an RFC 9457 `503` problem
detail that does not disclose internal service URIs.

CORS and Redis-backed rate limiting are implemented at the API Gateway. Rate-limit state is
stored in Redis so gateway replicas share consistent token-bucket state.

## Security

- `/api/**` requires a valid Bearer JWT.
- `/actuator/health` and its child endpoints remain public for infrastructure probes.
- CORS preflight requests remain public; the CORS policy still decides which browser origins and
  methods are allowed.
- All other unmatched paths are denied.
- The JWT issuer and audience are configured generically; the gateway has no Auth0-specific code.

Set both values before starting the gateway. The issuer must expose standard OpenID Connect
metadata and signing keys.

```bash
export JWT_ISSUER_URI='https://identity.example.com/'
export JWT_AUDIENCE='garage-api'
export SPRING_PROFILES_ACTIVE='dev-local'
./mvnw spring-boot:run
```

This increment validates access tokens only. Registration, password storage, token creation, and
refresh tokens belong in a dedicated identity service and should not be implemented in the API
Gateway.

```text
Frontend request
  -> CORS policy
  -> JWT validation           (issuer, audience, signature and expiry)
  -> route match              (routes/services.yml)
  -> RequestIdFilter          (correlation id, access log)
  -> UserIdHeaderFilter       (trusted JWT subject replaces X-User-Id)
  -> RequestRateLimiter       (Redis token bucket, per client)
  -> Retry                    (GET only, 2 retries, 50ms-500ms backoff)
  -> backend service
       transport failure      -> 503 problem detail
```

## Configuration

Select a profile externally:

```powershell
$env:SPRING_PROFILES_ACTIVE = 'dev-local'
.\mvnw.cmd spring-boot:run
```

Profiles: `dev-local` (Docker Compose or Minikube; `dev` is still accepted as an alias),
`dev-cloud` (Azure Container Apps), and `prod`. Both development profiles replace the forwarded
`X-User-Id` with a fixed development user ID after the JWT is validated; `prod` does not.

Each route resolves its target `uri` from an environment variable with a Compose default:
`PROJECT_SERVICE_URI` (defaults to `http://project-service:8080`), `DIAGNOSIS_SERVICE_URI`
(defaults to `http://diagnosis-service:8080`) and `REPOSITORY_INTEGRATION_SERVICE_URI`
(defaults to `http://repository-integration-service:8080`). Cloud deployments can override
these variables to use their ingress addresses; in Azure Container Apps that is the app name on
port 80, for example `http://repository-integration-service`.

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
