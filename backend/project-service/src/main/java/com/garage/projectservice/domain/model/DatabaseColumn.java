package com.garage.projectservice.domain.model;

public record DatabaseColumn(String name, String dataType, boolean nullable, boolean primaryKey) {}
