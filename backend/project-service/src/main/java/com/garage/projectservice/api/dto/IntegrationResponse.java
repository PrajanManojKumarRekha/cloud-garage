package com.garage.projectservice.api.dto;

import java.util.UUID;

public record IntegrationResponse(
    UUID id, String integrationType, String provider, String externalResourceId, String status) {}
