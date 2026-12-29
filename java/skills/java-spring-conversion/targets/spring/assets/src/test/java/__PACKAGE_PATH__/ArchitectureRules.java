package __PACKAGE__;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.classes;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noFields;

import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;
import com.tngtech.archunit.lang.CompositeArchRule;
import org.springframework.beans.factory.annotation.Autowired;

/**
 * Not named *Test: PMD would look for JUnit test methods, and ArchUnit runs these fields itself.
 */
@AnalyzeClasses(
    packagesOf = Application.class,
    importOptions = ImportOption.DoNotIncludeTests.class)
class ArchitectureRules {
  private static final String WEB = "..web..";
  private static final String SERVICE = "..service..";
  private static final String REPOSITORY = "..repository..";

  @ArchTest
  static final ArchRule LAYERS =
      CompositeArchRule.of(
              noClasses()
                  .that()
                  .resideInAPackage(WEB)
                  .should()
                  .dependOnClassesThat()
                  .resideInAPackage(REPOSITORY)
                  .allowEmptyShould(true))
          .and(
              noClasses()
                  .that()
                  .resideInAPackage(SERVICE)
                  .should()
                  .dependOnClassesThat()
                  .resideInAPackage(WEB)
                  .allowEmptyShould(true))
          .and(
              noClasses()
                  .that()
                  .resideInAPackage(REPOSITORY)
                  .should()
                  .dependOnClassesThat()
                  .resideInAnyPackage(WEB, SERVICE)
                  .allowEmptyShould(true));

  @ArchTest
  static final ArchRule SPRING_COMPONENT_PACKAGES =
      CompositeArchRule.of(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.web.bind.annotation.RestController")
                  .should()
                  .resideInAPackage(WEB)
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.stereotype.Controller")
                  .should()
                  .resideInAPackage(WEB)
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.web.bind.annotation.RestControllerAdvice")
                  .should()
                  .resideInAPackage(WEB)
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.stereotype.Service")
                  .should()
                  .resideInAPackage(SERVICE)
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.stereotype.Repository")
                  .should()
                  .resideInAPackage(REPOSITORY)
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("jakarta.persistence.Entity")
                  .should()
                  .resideInAPackage("..entity..")
                  .allowEmptyShould(true));

  /**
   * Spring binds, validates and writes the HTTP messages; see code-style.md of the conversion kit.
   */
  @ArchTest
  static final ArchRule CONTROLLERS_LEAVE_HTTP_TO_SPRING =
      noClasses()
          .that()
          .areAnnotatedWith("org.springframework.web.bind.annotation.RestController")
          .or()
          .areAnnotatedWith("org.springframework.stereotype.Controller")
          .should()
          .dependOnClassesThat()
          .resideInAnyPackage(
              "jakarta.servlet..",
              "com.fasterxml.jackson.core..",
              "com.fasterxml.jackson.databind..",
              "tools.jackson.core..",
              "tools.jackson.databind..",
              "java.util.zip..",
              "java.nio.charset..")
          .allowEmptyShould(true);

  @ArchTest
  static final ArchRule SERVICES_DO_NOT_KNOW_HTTP =
      noClasses()
          .that()
          .resideInAnyPackage(SERVICE, REPOSITORY, "..entity..", "..dto..")
          .should()
          .dependOnClassesThat()
          .resideInAPackage("jakarta.servlet..")
          .allowEmptyShould(true);

  @ArchTest
  static final ArchRule CONSTRUCTOR_INJECTION =
      noFields()
          .should()
          .beAnnotatedWith(Autowired.class)
          .orShould()
          .beAnnotatedWith("jakarta.inject.Inject")
          .orShould()
          .beAnnotatedWith("jakarta.annotation.Resource")
          .allowEmptyShould(true);
}
