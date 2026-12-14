package com.garage.userservice.identityresolution.cache;

import static org.assertj.core.api.Assertions.assertThat;

import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import org.junit.jupiter.api.Test;

class IdentityCacheKeyGeneratorTest {

  private final IdentityCacheKeyGenerator generator = new IdentityCacheKeyGenerator();

  @Test
  void generatesDeterministicSha256KeyWithoutRawIdentityClaims() {
    AuthenticatedIdentity identity =
        new AuthenticatedIdentity("https://garage.us.auth0.com/", "auth0|alice");

    String first = generator.generate(identity);
    String second = generator.generate(identity);

    assertThat(first)
        .isEqualTo(second)
        .matches("[0-9a-f]{64}")
        .doesNotContain(identity.issuer(), identity.subject());
  }

  @Test
  void issuerAndSubjectBothContributeToKey() {
    String original =
        generator.generate(new AuthenticatedIdentity("https://first.example/", "shared-subject"));
    String differentIssuer =
        generator.generate(new AuthenticatedIdentity("https://second.example/", "shared-subject"));
    String differentSubject =
        generator.generate(new AuthenticatedIdentity("https://first.example/", "other-subject"));

    assertThat(original).isNotEqualTo(differentIssuer).isNotEqualTo(differentSubject);
  }

  @Test
  void lengthPrefixesPreventAmbiguousIdentityPairs() {
    String first = generator.generate(new AuthenticatedIdentity("ab", "c"));
    String second = generator.generate(new AuthenticatedIdentity("a", "bc"));

    assertThat(first).isNotEqualTo(second);
  }
}
