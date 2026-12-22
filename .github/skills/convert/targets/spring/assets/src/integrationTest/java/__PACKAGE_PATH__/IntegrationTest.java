package __PACKAGE__;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Stream;
import org.jspecify.annotations.Nullable;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;

/**
 * Base class for tests that need the database. When TEST_JDBC_URL is set (a scratch database, for example the
 * one from docker/compose.scratch.yaml, loaded with the original schema and seed) it is used as is. Otherwise a
 * PostgreSQL Testcontainer is started and loaded from src/test/resources/schema/*.sql.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.MOCK)
@AutoConfigureMockMvc
public abstract class IntegrationTest {

  private static @Nullable PostgreSQLContainer<?> postgres;

  @DynamicPropertySource
  static void database(DynamicPropertyRegistry registry) throws Exception {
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
      postgres = new PostgreSQLContainer<>("postgres:16-alpine");
      postgres.start();
      try (var connection = postgres.createConnection("");
          var statement = connection.createStatement();
          Stream<Path> files = Files.list(Path.of("src/test/resources/schema"))) {
        for (Path file : files.filter(f -> f.toString().endsWith(".sql")).sorted().toList()) {
          statement.execute(Files.readString(file));
        }
      }
    }
    registry.add("spring.datasource.url", postgres::getJdbcUrl);
    registry.add("spring.datasource.username", postgres::getUsername);
    registry.add("spring.datasource.password", postgres::getPassword);
  }
}
