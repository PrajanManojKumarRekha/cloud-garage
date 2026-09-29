package com.garage.projectservice.domain.model;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;
import static org.assertj.core.api.Assertions.assertThatNullPointerException;

import java.util.stream.Stream;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

class ArchitectureTypeTest {

  @ParameterizedTest
  @MethodSource("validValues")
  void convertsApiValuesIgnoringCase(String value, ArchitectureType expected) {
    assertThat(ArchitectureType.fromValue(value)).isEqualTo(expected);
  }

  @ParameterizedTest
  @MethodSource("enumValues")
  void convertsEnumValuesToLowercase(ArchitectureType value, String expected) {
    assertThat(value.toValue()).isEqualTo(expected);
  }

  @ParameterizedTest
  @ValueSource(strings = {"", "distributed", "micro-services"})
  void rejectsInvalidValues(String value) {
    assertThatIllegalArgumentException().isThrownBy(() -> ArchitectureType.fromValue(value));
  }

  @ParameterizedTest
  @NullSource
  void rejectsNullValue(String value) {
    assertThatNullPointerException().isThrownBy(() -> ArchitectureType.fromValue(value));
  }

  private static Stream<Arguments> validValues() {
    return Stream.of(
        Arguments.of("monolith", ArchitectureType.MONOLITH),
        Arguments.of("MICROSERVICES", ArchitectureType.MICROSERVICES),
        Arguments.of("ServerLess", ArchitectureType.SERVERLESS),
        Arguments.of("hYbRiD", ArchitectureType.HYBRID),
        Arguments.of("unknown", ArchitectureType.UNKNOWN));
  }

  private static Stream<Arguments> enumValues() {
    return Stream.of(
        Arguments.of(ArchitectureType.MONOLITH, "monolith"),
        Arguments.of(ArchitectureType.MICROSERVICES, "microservices"),
        Arguments.of(ArchitectureType.SERVERLESS, "serverless"),
        Arguments.of(ArchitectureType.HYBRID, "hybrid"),
        Arguments.of(ArchitectureType.UNKNOWN, "unknown"));
  }
}
