package com.garage.projectservice.createproject.dto;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

import jakarta.validation.Validation;
import jakarta.validation.Validator;
import java.util.Set;
import java.util.stream.Collectors;
import org.junit.jupiter.api.Test;

class CreateProjectRequestTest {

  private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

  @Test
  void normalizesRequestFields() {
    CreateProjectRequest request =
        new CreateProjectRequest("  Cloud Garage  ", "  Project description  ", "  MICROSERVICES ");

    assertEquals("Cloud Garage", request.name());
    assertEquals("Project description", request.description());
    assertEquals("microservices", request.architectureType());
  }

  @Test
  void preservesNullFieldsForBeanValidation() {
    CreateProjectRequest request = new CreateProjectRequest(null, null, null);

    assertNull(request.name());
    assertNull(request.description());
    assertNull(request.architectureType());
  }

  @Test
  void validatesNormalizedRequestFields() {
    CreateProjectRequest request = new CreateProjectRequest("   ", null, " INVALID ");

    Set<String> invalidProperties =
        validator.validate(request).stream()
            .map(violation -> violation.getPropertyPath().toString())
            .collect(Collectors.toSet());

    assertEquals(Set.of("name", "description", "architectureType"), invalidProperties);
  }
}
