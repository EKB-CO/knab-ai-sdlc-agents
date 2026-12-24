package __PACKAGE__;

import org.jspecify.annotations.Nullable;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.MountableFile;

/**
 * Base class for tests that need the database. When TEST_JDBC_URL is set (a scratch database, for
 * example the one from docker/compose.scratch.yaml, loaded with the original schema and seed) it is
 * used as is. Otherwise a PostgreSQL Testcontainer is started and loaded from
 * src/test/resources/schema/*.sql.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.MOCK)
@AutoConfigureMockMvc
public abstract class IntegrationTest {

  private static @Nullable PostgreSQLContainer postgres;

  @DynamicPropertySource
  static synchronized void database(DynamicPropertyRegistry registry) {
    @Nullable String url = System.getenv("TEST_JDBC_URL");
    if (url != null && !url.isBlank()) {
      registry.add("spring.datasource.url", () -> url);
      registry.add(
          "spring.datasource.username",
          () -> System.getenv().getOrDefault("TEST_JDBC_USERNAME", "postgres"));
      registry.add(
          "spring.datasource.password",
          () -> System.getenv().getOrDefault("TEST_JDBC_PASSWORD", "postgres"));
      return;
    }
    if (postgres == null) {
      // The image runs these files in name order with psql before it accepts connections.
      postgres =
          new PostgreSQLContainer("postgres:16-alpine")
              .withCopyFileToContainer(
                  MountableFile.forHostPath("src/test/resources/schema"),
                  "/docker-entrypoint-initdb.d/");
      postgres.start();
    }
    registry.add("spring.datasource.url", postgres::getJdbcUrl);
    registry.add("spring.datasource.username", postgres::getUsername);
    registry.add("spring.datasource.password", postgres::getPassword);
  }
}
