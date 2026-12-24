package __PACKAGE__;

import org.junit.jupiter.api.Test;

class ApplicationIT extends IntegrationTest {

  @Test
  void contextLoadsAgainstTheExistingSchema() {
    // ddl-auto=validate: the context only starts when every entity matches the schema.
  }
}
