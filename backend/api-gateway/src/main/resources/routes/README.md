# Route definitions

Each backend service has its own route definition file in this directory.

Route files are imported by name from `spring.config.import` in `application.yml`. Spring Boot
does not automatically load arbitrary YAML files from a classpath directory — a directory import
only looks for `application.yml`.

## Adding a new service

1. Add `<service-name>.yml` in this directory, following `project-service.yml`.
2. Add `classpath:/routes/<service-name>.yml` to `spring.config.import` in `application.yml`.
3. Set the route `uri` from an environment variable with a sensible in-cluster default, the same
   way `PROJECT_SERVICE_URI` is done.

The import is deliberately not marked `optional:` — a missing or renamed route file fails startup
instead of silently producing a gateway with no routes.

## Removing a service

1. Delete the service's route file.
2. Remove its corresponding entry from `spring.config.import` in `application.yml`.

## Future improvement

After the MVP, automatic route discovery can be considered if the number of backend services
grows enough to justify a custom route-loading mechanism.
