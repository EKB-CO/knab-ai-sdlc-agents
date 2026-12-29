	implementation("org.jspecify:jspecify")
	// conv:dependencies  (pinned packages from decisions.md go here, one line each)

	testImplementation("org.testcontainers:testcontainers-junit-jupiter")
	testImplementation("org.testcontainers:testcontainers-postgresql")
	testImplementation("com.tngtech.archunit:archunit-junit5:__ARCHUNIT_VERSION__")

	errorprone("com.google.errorprone:error_prone_core:__ERRORPRONE_VERSION__")
	errorprone("com.uber.nullaway:nullaway:__NULLAWAY_VERSION__")
	spotbugsPlugins("com.h3xstream.findsecbugs:findsecbugs-plugin:__FINDSECBUGS_VERSION__")
