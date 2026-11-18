package com.garage.projectservice.getprojectcontext.cache;

import java.time.Duration;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;

/**
 * Redis-backed Get Project Context cache settings. When disabled, every request is served from
 * PostgreSQL.
 */
@ConfigurationProperties(prefix = "garage.project-context-cache")
public record ProjectContextCacheProperties(
    @DefaultValue("true") boolean enabled, @DefaultValue("10m") Duration ttl) {}
