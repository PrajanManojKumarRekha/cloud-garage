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

CORS, rate limiting, and auth token validation are scoped to a separate ticket and are
intentionally not implemented in this module yet.

```text
Frontend request -> route match (routes/<service>.yml) -> backend service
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
