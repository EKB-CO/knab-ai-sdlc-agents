
description = "Converted from __SOURCE__"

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
    finalizedBy(tasks.jacocoTestReport)
}

val integrationTest = tasks.register<Test>("integrationTest") {
    description = "Runs integration tests (*IT) against a real PostgreSQL."
    group = "verification"
    testClassesDirs = sourceSets["integrationTest"].output.classesDirs
    classpath = sourceSets["integrationTest"].runtimeClasspath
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
    toolVersion = "__PMD_VERSION__"
    ruleSets = listOf("category/java/errorprone.xml")
    isConsoleOutput = true
    isIgnoreFailures = false
}

tasks.check {
    dependsOn(integrationTest, tasks.jacocoTestCoverageVerification)
}
