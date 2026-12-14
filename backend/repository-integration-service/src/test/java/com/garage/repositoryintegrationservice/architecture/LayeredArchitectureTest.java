package com.garage.repositoryintegrationservice.architecture;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

@AnalyzeClasses(packages = "com.garage.repositoryintegrationservice")
class LayeredArchitectureTest {

  private static final String ROOT = "com.garage.repositoryintegrationservice";

  @ArchTest
  static final ArchRule CONTROLLERS_MUST_NOT_ACCESS_REPOSITORIES =
      noClasses()
          .that()
          .resideInAPackage("..api.controllers..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage("..repository..")
          .because("controllers delegate to feature services")
          .allowEmptyShould(true);

  @ArchTest
  static final ArchRule REPOSITORIES_MUST_NOT_DEPEND_ON_UPPER_LAYERS =
      noClasses()
          .that()
          .resideInAPackage("..repository..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage("..api..", "..service..")
          .because("repositories only provide feature data access")
          .allowEmptyShould(true);

  @ArchTest
  static final ArchRule INTEGRATIONS_MUST_NOT_DEPEND_ON_CONTROLLERS =
      noClasses()
          .that()
          .resideInAPackage("..integrations..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage("..api.controllers..")
          .because("integrations are called by feature services, not HTTP adapters")
          .allowEmptyShould(true);

  // Controllers reach providers and credentials only through a feature service, so tokens and
  // provider HTTP calls never sit in the HTTP layer.
  @ArchTest
  static final ArchRule CONTROLLERS_MUST_NOT_ACCESS_INTEGRATIONS =
      noClasses()
          .that()
          .resideInAPackage("..api.controllers..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage(ROOT + "..integrations..")
          .because("controllers delegate to feature services, which own provider and token access")
          .allowEmptyShould(true);

  // No allowEmptyShould: the domain package exists, so an empty match means the rule is broken.
  // The targets are anchored to this service so library packages such as org.assertj.core.api or
  // org.springframework.data.repository, used by tests in the domain package, do not match.
  @ArchTest
  static final ArchRule DOMAIN_MUST_NOT_DEPEND_ON_OTHER_LAYERS =
      noClasses()
          .that()
          .resideInAPackage(ROOT + "..domain..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage(
              ROOT + "..api..",
              ROOT + "..service..",
              ROOT + "..repository..",
              ROOT + "..integrations..")
          .because("entities are shared by every feature and must not depend on any of them");

  private LayeredArchitectureTest() {}
}
