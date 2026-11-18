package com.garage.projectservice.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "garage.management")
public record ActuatorExposureProperties(boolean exposeMetrics) {}
