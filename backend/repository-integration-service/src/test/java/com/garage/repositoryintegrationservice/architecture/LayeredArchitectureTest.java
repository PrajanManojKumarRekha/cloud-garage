package com.garage.repositoryintegrationservice.architecture;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

@AnalyzeClasses(packages = "com.garage.repositoryintegrationservice")
class LayeredArchitectureTest {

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

  // No allowEmptyShould: the domain package exists, so an empty match means the rule is broken.
  @ArchTest
  static final ArchRule DOMAIN_MUST_NOT_DEPEND_ON_OTHER_LAYERS =
      noClasses()
          .that()
          .resideInAPackage("..domain..")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage("..api..", "..service..", "..repository..", "..integrations..")
          .because("entities are shared by every feature and must not depend on any of them");

  private LayeredArchitectureTest() {}
}
