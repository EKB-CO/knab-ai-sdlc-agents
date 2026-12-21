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

@AnalyzeClasses(packages = "__PACKAGE__", importOptions = ImportOption.DoNotIncludeTests.class)
class ArchitectureTest {
  @ArchTest
  static final ArchRule LAYERS =
      CompositeArchRule.of(
              noClasses()
                  .that()
                  .resideInAPackage("..web..")
                  .should()
                  .dependOnClassesThat()
                  .resideInAPackage("..repository..")
                  .allowEmptyShould(true))
          .and(
              noClasses()
                  .that()
                  .resideInAPackage("..service..")
                  .should()
                  .dependOnClassesThat()
                  .resideInAPackage("..web..")
                  .allowEmptyShould(true))
          .and(
              noClasses()
                  .that()
                  .resideInAPackage("..repository..")
                  .should()
                  .dependOnClassesThat()
                  .resideInAnyPackage("..web..", "..service..")
                  .allowEmptyShould(true));

  @ArchTest
  static final ArchRule SPRING_COMPONENT_PACKAGES =
      CompositeArchRule.of(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.web.bind.annotation.RestController")
                  .should()
                  .resideInAPackage("..web..")
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.stereotype.Controller")
                  .should()
                  .resideInAPackage("..web..")
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.web.bind.annotation.RestControllerAdvice")
                  .should()
                  .resideInAPackage("..web..")
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.stereotype.Service")
                  .should()
                  .resideInAPackage("..service..")
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("org.springframework.stereotype.Repository")
                  .should()
                  .resideInAPackage("..repository..")
                  .allowEmptyShould(true))
          .and(
              classes()
                  .that()
                  .areAnnotatedWith("jakarta.persistence.Entity")
                  .should()
                  .resideInAPackage("..entity..")
                  .allowEmptyShould(true));

  @ArchTest
  static final ArchRule CONSTRUCTOR_INJECTION =
      noFields()
          .should()
          .beAnnotatedWith(Autowired.class)
          .orShould()
          .beAnnotatedWith("jakarta.inject.Inject")
          .orShould()
          .beAnnotatedWith("jakarta.annotation.Resource");
}
