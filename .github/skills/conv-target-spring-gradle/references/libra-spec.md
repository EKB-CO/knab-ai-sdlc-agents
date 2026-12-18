specification
**Source:** [`bawaggroup/libra-gradle-archetypes`](https://github.com/bawaggroup/libra-gradle-archetypes), `master`, reviewed at `f69a6b004df9a31fd8046d2d54a508f26c760cc7`. Behavior below is derived from the source; generation was not executed in the review environment.
## What this project does
This repository is a **generator**, not the application to build or deploy. Its root Gradle project, `gradle-archetype`, uses `com.orctom.archetype` 1.4.8 to render a Spring Boot Java service from `src/main/resources/templates/__serviceName__/`. Optional templates under `src/main/resources/templates/extensions/` add BAWAG-specific application code and configuration. Use this generator for the initial scaffold instead of creating an unrelated service with Spring Initializr.
The generated project at this revision targets Java 8 and uses Spring Boot 2.2.4.RELEASE. Its template includes a Gradle 6.0.1 wrapper. These versions describe the existing scaffold, not a recommendation for new production deployments. Do not silently upgrade or replace the stack during generation.
## Inputs to `generate`
Set `systemProp.<key>` in the **generator root** `gradle.properties` in a disposable checkout. These are JVM system properties, not Gradle `-P` project properties. The checked-in values are an example, not safe defaults for naming a new service.
| Key | Checked-in value | Meaning and constraints |
| --- | --- | --- |
| `group` | `com.bawagpsk.msa` | Java base group. Keep this value: extension copy destinations hard-code `com/bawagpsk/msa`, even though the generator also uses `group` in the `basePackage` binding. |
| `domain` | `lucy` | Domain identifier used in Java packages and deployment configuration. Supply a valid lowercase Java package segment. If unset or empty, the task uses `default`. |
| `name` | `lucy-pfm-analytics` | Required service slug. Use `<domain>-<service>` with lowercase hyphen-separated words and ensure the derived suffix is a valid Java package segment. The generator strips everything through the first hyphen and removes the remaining hyphens for the package (`pfmanalytics`). The full slug names the output directory and contract. |
| `version` | `1.0.0` | Initial application version. If unset or empty, the task uses `1.0-SNAPSHOT`. |
| `serviceType` | `business` | Required and case-sensitive. `business` selects gateway type `gw`; `core` selects `internal`. Other values fail Gradle configuration. |
| `include` | `lucy,lucy-database,lucy-allegro` | Comma-separated extension IDs. Use no spaces: the task splits on commas and does not trim. Set `systemProp.include=` for the base scaffold only. The README documents `-Dinclude=...` as a command-line override. |
Use only the exact extension IDs below. The task does not explicitly reject unknown IDs, so a successful run is not proof that the requested extension was applied.
| Extension | What to expect from the source |
| --- | --- |
| `lucy` | Base Lucy application code, including controller/service examples, configuration, logging, and unit/integration test templates. |
| `lucy-database` | Lucy database configuration and Java database examples, a migration template, dependency additions, and database Helm values. Select alongside `lucy`. |
| `lucy-allegro` | Lucy Allegro connector and transaction examples, local configuration, and dependency additions. Select alongside `lucy`. |
| `craftsmen-allegro` | Craftsmen Allegro dependencies and local configuration. Java templates exist, but at this revision they are under `logic/connector` and sibling directories, not `logic/main`; the task's Java copy step therefore does not place them in the generated service. |
| `craftsmen-database` | Craftsmen local/bootstrap database configuration and a migration template. Java entity and repository templates are under `logic/entity` and `logic/repository`, not `logic/main`; do not assume they appear in the generated service. |
## Generate a service
1. Check out the archetype repository in a disposable workspace. Use an approved, compatible Gradle/JDK pair for the **generator**. There is no root `gradlew` at the reviewed revision; the wrapper in the templates is for the generated service, not for bootstrapping `generate`.
2. Before running Gradle, configure the approved BAWAG Nexus mirrors for the Gradle distribution (if needed), project/buildscript artifacts, and plugin resolution. The checked-in generator references Maven Central and uses the Gradle plugin DSL; do not use those public endpoints as a fallback. Stop and report the blocker if approved tooling or mirrors are unavailable.
3. Configure the requested service in the root `gradle.properties`. For example, to scaffold a Lucy payments service without database or Allegro additions:
   ```properties
   systemProp.group=com.bawagpsk.msa
   systemProp.domain=lucy
   systemProp.name=lucy-payments
   systemProp.version=1.0.0-SNAPSHOT
   systemProp.serviceType=business
   systemProp.include=lucy
   ```
4. From the archetype repository root, run:
   ```sh
   gradle --no-daemon generate
   ```
   With the example properties, `gradle --no-daemon -Dinclude=lucy,lucy-database generate` requests the database extension too. Treat regeneration as destructive to prior scaffold output: `generate` depends on `cleanArchetype`. Copy finished output out of `generated/` before making application changes.
## Output contract
The expected application root is `generated/<name>/`; the generator repository ignores this directory. The base scaffold includes `settings.gradle`, `build.gradle`, `build.config.gradle`, wrapper files, `contract/<name>-contract.yaml`, a Spring Boot entry point under `src/main/java`, resource configuration, a Dockerfile, a Jenkinsfile, and deployment values. For `lucy-payments`, expect the Java package `com.bawagpsk.msa.lucy.payments` and the database schema binding `lucy_payments`.
The task collects selected extension dependency and Helm snippets for insertion into the base templates. After rendering, it copies extension `logic/main`, `logic/test/java`, and `logic/test/resources` into the service, copies migration trees for IDs containing `database`, and handles a fixed set of service resources (`bootstrap.yaml`, `bootstrap-local.yaml`, `application.yaml`, `application-local.yaml`, and `logback.xml`). Existing YAML maps are merged recursively; overlapping scalar values are replaced by extension values. This is not a general-purpose merge for arbitrary YAML structures. The final action deletes the intermediate `generated/extensions/` directory.
`generate` scaffolds the service. It does **not** compile or test it, generate Java from the OpenAPI contract, start application infrastructure, or deploy it. The generated build invokes Swagger code generation as part of `compileJava`, reading `contract/<name>-contract.yaml` and writing under `build/generated-sources/`.
## Handoff for a Spring Boot build skill
1. Use the requested name, domain, type, version, and extensions. Run the archetype rather than claiming success from the source templates. Verify `generated/<name>/` contains the renamed contract, correctly named Gradle project, Spring Boot entry point in the expected package, and representative files for each requested extension. Check for unresolved archetype tokens (`@name@` syntax, e.g. `@serviceName@`, `@basePackage@`, `@dependencies@`) in those files without flagging legitimate Spring placeholders such as `${...}`.
2. Copy the contents of `generated/<name>/`, including hidden files, into the application workspace. Work from that root, not from the generator root. Add the requested business logic and update the OpenAPI contract there rather than editing generated Swagger Java.
3. Before executing the generated build, remove the hard-coded sample Nexus credentials from `build.config.gradle` and the hard-coded `spring.cloud.config.token` from `src/main/resources/bootstrap.yaml`. Use approved secret injection, never commit these values, and redirect all artifact, plugin, and wrapper resolution to BAWAG Nexus. Review legacy dependency versions and deployment defaults before production use. Preserve the generated Jenkins pipeline and follow BAWAG CI/CD conventions for any requested pipeline changes.
4. In the application workspace, use the generated wrapper only after its distribution URL is configured to use the approved mirror. Run `./gradlew --no-daemon build` on a compatible JDK. Report **scaffold generated** and **application build passed** separately; neither status implies deployment.