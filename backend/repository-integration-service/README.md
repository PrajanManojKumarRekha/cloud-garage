# Garage Repository Integration Service

Spring Boot service that will own Garage's connections to GitHub and Bitbucket: OAuth connect
flows, token storage and refresh, repository linking, and internal file reads for Diagnosis
Service. It is being split out of Project Service under SCRUM-113.

This is the skeleton (SCRUM-116): it starts, exposes health probes and passes CI. Data models,
Docker setup and the moved integration code arrive in SCRUM-120, SCRUM-121 and SCRUM-138–141.

## Requirements

- Java 21 (Maven is provided by the wrapper)

## Architecture

Same rules as Project Service:

```text
HTTP request -> controller -> feature service -> feature repository/integration
```

- Controllers contain HTTP concerns only and never call repositories or integrations.
- External systems live under `integrations`, grouped by job: `config`, `providers`,
  `credentials`, `files` and `models`.

ArchUnit enforces these boundaries in the test suite.

## Running locally

```bash
SPRING_PROFILES_ACTIVE=dev-local SERVER_PORT=8083 ./mvnw spring-boot:run
curl localhost:8083/actuator/health/readiness
```

`SERVER_PORT` is optional; the default 8080 collides with the API Gateway when both run outside
Docker.

## Build and quality checks

```bash
./mvnw spotless:apply   # format
./mvnw verify           # tests, Spotless and Checkstyle
```
