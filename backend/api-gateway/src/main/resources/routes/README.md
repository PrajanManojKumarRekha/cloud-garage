# Route definitions

All backend routes are defined in one shared list in `services.yml`, imported
explicitly by `spring.config.import` in `application.yml`.

## Why one shared list?

Spring Boot replaces a list when the same property is defined in multiple
configuration sources; it does not append the entries. Separate service files
that each define `spring.cloud.gateway.server.webflux.routes` therefore override
one another, even when their route IDs differ. This caused Project Service
routing tests to return 404 when a separate Diagnosis route list was imported.
Reversing import order would only change which service loses its routes.

See [Spring Boot: Merging Complex Types](https://docs.spring.io/spring-boot/reference/features/external-config.html#features.external-config.typesafe-configuration-properties.merging-complex-types).

## Adding or removing a service

1. Edit the shared `routes` list in `services.yml`; use unique route IDs.
2. Resolve each target `uri` from a service-specific environment variable with a
   sensible Compose default, following `PROJECT_SERVICE_URI` and
   `DIAGNOSIS_SERVICE_URI`. Cloud deployments can override these addresses.
3. Keep specific routes ahead of general routes using explicit order where
   necessary. Routes are evaluated in order: lower order numbers execute first.
   Diagnosis health (order: -1) maps GET `/api/v1/diagnoses/health` to `/health`
   without identity checks. Project-nested routes must come before the general
   project-service route: `/api/v1/projects/{id}/diagnoses/**` reaches Diagnosis
   Service and `/api/v1/projects/{id}/integrations/**` reaches Repository
   Integration Service instead of Project Service.
4. Run the gateway tests, including Project Service routing, before merging.

Do not add another imported file defining the same route list. Adding a service
no longer requires another import line. Keep the shared file's import mandatory
so a missing file fails startup. Route changes do not bypass gateway authentication.

## Shared-list verification

On 2026-10-22, `clean verify` passed all 17 gateway tests after consolidation,
including the previously failing Project Service checks. Live authenticated
requests through gateway port 8080 returned HTTP 200 for both Diagnosis health
(`{"status":"UP"}`) and the Project Service list. Diagnosis health without a
token returned HTTP 401. The Project Service route settings were preserved.
