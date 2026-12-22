import net.ltgt.gradle.errorprone.CheckSeverity
import net.ltgt.gradle.errorprone.errorprone

// Scaffold for a converted Spring Boot 3 service (Java 21, Gradle wrapper, PostgreSQL).
// Replace every __PLACEHOLDER__ with the latest stable version (Spring Boot: latest 3.x) at scaffold time,
// record the resolved versions in .conversion/<slice>/run.json, and never lower a quality setting below.
plugins {
    java
    jacoco
    checkstyle
    pmd
    id("org.springframework.boot") version "__SPRING_BOOT_VERSION__"
    id("io.spring.dependency-management") version "__DEPENDENCY_MANAGEMENT_VERSION__"
    id("com.diffplug.spotless") version "__SPOTLESS_PLUGIN_VERSION__"
    id("com.github.spotbugs") version "__SPOTBUGS_PLUGIN_VERSION__"
    id("net.ltgt.errorprone") version "__ERRORPRONE_PLUGIN_VERSION__"
}

group = "__GROUP_ID__"
version = "0.1.0"
description = "Converted from __SOURCE__"

java {
    toolchain { languageVersion = JavaLanguageVersion.of(21) }
}

repositories {
    mavenCentral()
}

// Integration tests (*IT) live in their own source set and run in their own task (wired into check).
sourceSets {
    create("integrationTest") {
        compileClasspath += sourceSets.main.get().output + sourceSets.test.get().output
        runtimeClasspath += sourceSets.main.get().output + sourceSets.test.get().output
    }
}
val integrationTestImplementation: Configuration by configurations.getting {
    extendsFrom(configurations.testImplementation.get())
}
val integrationTestRuntimeOnly: Configuration by configurations.getting {
    extendsFrom(configurations.testRuntimeOnly.get())
}

dependencies {
    implementation("org.jspecify:jspecify:__JSPECIFY_VERSION__")
    implementation("org.springframework.boot:spring-boot-starter-web")
    implementation("org.springframework.boot:spring-boot-starter-validation")
    implementation("org.springframework.boot:spring-boot-starter-data-jpa")
    implementation("org.springframework.boot:spring-boot-starter-jdbc")
    runtimeOnly("org.postgresql:postgresql")
    // conv:dependencies  (pinned packages from decisions.md go here, one line each)

    testImplementation("org.springframework.boot:spring-boot-starter-test")
    testImplementation("org.testcontainers:junit-jupiter")
    testImplementation("org.testcontainers:postgresql")
    testImplementation("com.tngtech.archunit:archunit-junit5:__ARCHUNIT_VERSION__")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")

    errorprone("com.google.errorprone:error_prone_core:__ERRORPRONE_VERSION__")
    errorprone("com.uber.nullaway:nullaway:__NULLAWAY_VERSION__")
    spotbugsPlugins("com.h3xstream.findsecbugs:findsecbugs-plugin:__FINDSECBUGS_VERSION__")
}

tasks.withType<JavaCompile>().configureEach {
    options.encoding = "UTF-8"
    options.compilerArgs.addAll(listOf("-Xlint:all", "-Werror"))
    options.errorprone {
        disable("UnusedVariable", "JavaTimeDefaultTimeZone")
        check("NullAway", CheckSeverity.ERROR)
        check("RequireExplicitNullMarking", CheckSeverity.ERROR)
        option("NullAway:OnlyNullMarked", "true")
        option("NullAway:JSpecifyMode", "true")
    }
}

tasks.test {
    useJUnitPlatform()
    finalizedBy(tasks.jacocoTestReport)
}

val integrationTest = tasks.register<Test>("integrationTest") {
    description = "Runs integration tests (*IT) against a real PostgreSQL."
    group = "verification"
    testClassesDirs = sourceSets["integrationTest"].output.classesDirs
    classpath = sourceSets["integrationTest"].runtimeClasspath
    useJUnitPlatform()
    shouldRunAfter(tasks.test)
}

// Coverage counts unit and integration tests together. The application entry class is the only
// exclusion; it is a reported exemption ("framework-startup-file"), never extended without the profile.
val coverageExcludes = listOf("**/Application.class")

jacoco {
    toolVersion = "__JACOCO_VERSION__"
}

tasks.jacocoTestReport {
    dependsOn(tasks.test, integrationTest)
    executionData(tasks.test.get(), integrationTest.get())
    classDirectories.setFrom(files(classDirectories.files.map { fileTree(it) { exclude(coverageExcludes) } }))
    reports {
        xml.required = true
        html.required = true
    }
}

tasks.jacocoTestCoverageVerification {
    dependsOn(tasks.test, integrationTest)
    executionData(tasks.test.get(), integrationTest.get())
    classDirectories.setFrom(files(classDirectories.files.map { fileTree(it) { exclude(coverageExcludes) } }))
    violationRules {
        // Minimum comes from conversion.profile.yaml gates.coverage.min (Knab default 0.90).
        rule {
            limit {
                counter = "LINE"
                value = "COVEREDRATIO"
                minimum = "__COVERAGE_MIN__".toBigDecimal()
            }
        }
        rule {
            limit {
                counter = "BRANCH"
                value = "COVEREDRATIO"
                minimum = "__COVERAGE_MIN__".toBigDecimal()
            }
        }
    }
}

spotless {
    java {
        googleJavaFormat()
        removeUnusedImports()
        target("src/**/*.java")
    }
}

checkstyle {
    toolVersion = "__CHECKSTYLE_VERSION__"
    configFile = file("config/checkstyle/checkstyle.xml")
    isIgnoreFailures = false
}

spotbugs {
    effort.set(com.github.spotbugs.snom.Effort.MAX)
    reportLevel.set(com.github.spotbugs.snom.Confidence.MEDIUM)
    excludeFilter.set(file("config/spotbugs/spotbugs-exclude.xml"))
}

pmd {
    ruleSets = listOf("category/java/errorprone.xml")
    isConsoleOutput = true
    isIgnoreFailures = false
}

tasks.check {
    dependsOn(integrationTest, tasks.jacocoTestCoverageVerification)
}
