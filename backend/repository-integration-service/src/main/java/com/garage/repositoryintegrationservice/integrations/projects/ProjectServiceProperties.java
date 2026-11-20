package com.garage.repositoryintegrationservice.integrations.projects;

import java.net.URI;
import org.springframework.boot.context.properties.ConfigurationProperties;

/** Where Project Service is, such as http://project-service:8080. */
@ConfigurationProperties(prefix = "garage.project-service")
public record ProjectServiceProperties(URI uri) {}

package com.garage.repositoryintegrationservice.integrations.projects;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("garage.project-service")
public record ProjectServiceProperties(String baseUrl, String internalSecret) {}
