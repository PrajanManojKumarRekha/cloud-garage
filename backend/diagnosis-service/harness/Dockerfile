# The benchmark harness image: k6 plus the standard-library Python harness in app/harness.
# Build from backend/diagnosis-service (Dockerfile.dockerignore keeps the context to the harness):
#   docker build -f harness/Dockerfile -t garage/sandbox-harness:dev .
# Settings come from the environment at run time (see app/harness/settings.py); the results token is never
# baked in.
FROM grafana/k6:0.54.0

USER root
RUN apk add --no-cache python3
WORKDIR /harness
COPY app/__init__.py app/__init__.py
COPY app/harness app/harness
# Readable by the unprivileged k6 user whatever the permissions were on the build machine.
RUN chmod -R a+rX /harness

USER k6
ENTRYPOINT ["python3", "-m", "app.harness"]
