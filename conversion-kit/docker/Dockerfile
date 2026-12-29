# Conversion workstation: JDK 21, Node, Chromium for Playwright, Gradle (to create wrappers) and GitHub Copilot CLI.
# No secrets are baked in: credentials come from the environment when the container runs.
#
# Build through conversion-kit/scripts/conv-container.sh build (it resolves GRADLE_VERSION). Manually, from the library root:
#   docker build -f conversion-kit/docker/Dockerfile --build-arg GRADLE_VERSION=<current> --build-arg UID=$(id -u) --build-arg GID=$(id -g) -t conv-kit conversion-kit/docker
# GRADLE_VERSION is only used to run `gradle wrapper`; every converted project commits and uses its own wrapper.
FROM node:22-bookworm-slim AS node

FROM eclipse-temurin:21-jdk-noble

ARG GRADLE_VERSION
ARG UID=1000
ARG GID=1000

RUN test -n "${GRADLE_VERSION}" || (echo "GRADLE_VERSION build argument is required" >&2; exit 1)

RUN apt-get update \
 && apt-get install -y --no-install-recommends git curl unzip ca-certificates jq ripgrep postgresql-client python3 \
 && rm -rf /var/lib/apt/lists/*

# Node from the official image (newer glibc here than there, so the binary runs).
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && ln -s ../lib/node_modules/corepack/dist/corepack.js /usr/local/bin/corepack \
 && corepack enable

# Gradle, only to bootstrap wrappers.
RUN curl -fsSL "https://services.gradle.org/distributions/gradle-${GRADLE_VERSION}-bin.zip" -o /tmp/gradle.zip \
 && unzip -q /tmp/gradle.zip -d /opt \
 && ln -s "/opt/gradle-${GRADLE_VERSION}/bin/gradle" /usr/local/bin/gradle \
 && rm /tmp/gradle.zip

# GitHub Copilot CLI and Playwright system libraries. The suite's own @playwright/test version fetches its
# matching Chromium into /ms-playwright (npx playwright install chromium).
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN npm install -g @github/copilot playwright \
 && npx playwright install-deps chromium \
 && mkdir -p /ms-playwright \
 && rm -rf /var/lib/apt/lists/*

# Non-root user that matches the host user, so files written to the mounted workspace belong to you.
RUN (userdel -r ubuntu 2>/dev/null || true) \
 && groupadd -g "${GID}" conv \
 && useradd -m -u "${UID}" -g "${GID}" -s /bin/bash conv \
 && chown -R conv:conv /ms-playwright \
 && mkdir -p /work /source /kit /home/conv/.copilot /home/conv/.gradle /home/conv/.npm \
 && chown -R conv:conv /work /home/conv

COPY entrypoint.sh /usr/local/bin/conv-entrypoint
RUN chmod +x /usr/local/bin/conv-entrypoint

USER conv
WORKDIR /work
ENV HOME=/home/conv \
    GRADLE_USER_HOME=/home/conv/.gradle \
    npm_config_cache=/home/conv/.npm

ENTRYPOINT ["/usr/local/bin/conv-entrypoint"]
CMD ["copilot"]
