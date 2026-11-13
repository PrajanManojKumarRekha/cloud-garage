FROM maven:3.9.11-eclipse-temurin-21 AS build
WORKDIR /workspace

COPY .mvn/ .mvn/
COPY mvnw pom.xml ./
RUN chmod +x mvnw && ./mvnw -B -DskipTests dependency:go-offline

COPY src/ src/
RUN ./mvnw -B -DskipTests package \
    && java -Djarmode=tools -jar target/repository-integration-service-*.jar \
        extract --layers --destination target/extracted

FROM eclipse-temurin:21-jre
WORKDIR /application

RUN apt-get update \
    && apt-get install --yes --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=build --chown=1001:1001 /workspace/target/extracted/dependencies/ ./
COPY --from=build --chown=1001:1001 /workspace/target/extracted/spring-boot-loader/ ./
COPY --from=build --chown=1001:1001 /workspace/target/extracted/snapshot-dependencies/ ./
COPY --from=build --chown=1001:1001 \
    /workspace/target/extracted/application/repository-integration-service-*.jar application.jar

USER 1001
EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=3 \
    CMD curl --fail --silent http://localhost:8080/actuator/health/readiness || exit 1

ENTRYPOINT ["java", "-jar", "application.jar"]
