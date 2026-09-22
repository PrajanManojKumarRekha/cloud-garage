# Route definitions

Every file in this directory is auto-imported by `application.yml`
(`spring.config.import: optional:classpath:/routes/`). One file per backend service.

## Adding a new service

1. Add `<service-name>.yml` here with its route block, following `project-service.yml`.
2. Set `uri` from an environment variable with a sane in-cluster default, the same way
   `PROJECT_SERVICE_URI` is done.
3. Nothing else changes — no existing file in this module is edited to add a service.

## Removing a service

Delete its file. No other file references it.
