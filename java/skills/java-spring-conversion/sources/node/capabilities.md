# Capability catalog: Node side to Spring Boot 4

Same columns and meaning as `<skill>/sources/react/capabilities.md`. `package` is a Maven coordinate
`group:artifact` **without a version**: managed by the Spring Boot BOM when it is a Boot starter, otherwise pin the
newest version compatible with the profile's Spring Boot 4 version and Java 21 at decision time and record it. In Gradle it becomes
`implementation("group:artifact:version")`. Registry facts are looked up live.

| Capability | Option | kind | package | fit | compat | foot | review |
|---|---|---|---|---|---|---|---|
| be.validation | Bean Validation (`spring-boot-starter-validation`) | builtin | | 0.95 | | | |
| be.validation | Hand-written validation in the controllers | custom | | 0.4 | | | |
| be.http-client | Spring RestClient (`spring-boot-starter-restclient`) | builtin | | 0.95 | | | |
| be.http-client | OpenFeign | package | `org.springframework.cloud:spring-cloud-starter-openfeign` | 0.6 | 0.7 | 0.5 | |
| be.security-headers | Spring Security headers | package | `org.springframework.boot:spring-boot-starter-security` | 0.9 | 1.0 | 0.6 | |
| be.security-headers | Servlet filter setting the same headers | custom | | 0.7 | | 0.95 | |
| be.cors | `WebMvcConfigurer` CORS mapping | builtin | | 0.95 | | | |
| be.auth-jwt | Spring Security OAuth2 resource server (JWT) | package | `org.springframework.boot:spring-boot-starter-security-oauth2-resource-server` | 0.9 | 1.0 | 0.5 | |
| be.auth-jwt | jjwt | package | `io.jsonwebtoken:jjwt-api` | 0.6 | 0.9 | 0.85 | |
| be.password-hashing | spring-security-crypto (BCrypt) | package | `org.springframework.security:spring-security-crypto` | 0.95 | 1.0 | 0.9 | |
| be.logging | SLF4J + Logback (Boot default) | builtin | | 1.0 | | | |
| be.dates | `java.time` | builtin | | 1.0 | | | |
| be.utilities | JDK collections and streams | builtin | | 0.95 | | | |
| be.uuid | `java.util.UUID` | builtin | | 1.0 | | | |
| be.mail | Spring Boot Mail | package | `org.springframework.boot:spring-boot-starter-mail` | 0.95 | 1.0 | 0.8 | |
| be.cache | Spring Data Redis | package | `org.springframework.boot:spring-boot-starter-data-redis` | 0.9 | 1.0 | 0.6 | |
| be.rate-limit | `HandlerInterceptor` with a token bucket | custom | | 0.7 | | 0.95 | |
| be.rate-limit | Bucket4j | package | `com.bucket4j:bucket4j_jdk17-core` | 0.75 | 0.9 | 0.85 | |
| be.openapi | springdoc-openapi (3.x line for Boot 4) | package | `org.springdoc:springdoc-openapi-starter-webmvc-ui` | 0.9 | 0.95 | 0.6 | |
| be.openapi | No API docs endpoint | custom | | 0.5 | | 1.0 | |
| be.file-upload | Spring MVC multipart (`MultipartFile`) | builtin | | 1.0 | | | |
| be.persistence | Spring Data JPA + `JdbcClient` for raw SQL | builtin | | 0.95 | | | |
| be.config | `@Value` / `@ConfigurationProperties` with the same env vars | builtin | | 1.0 | | | |
| be.scheduling | `@Scheduled` | builtin | | 0.95 | | | |
| be.websocket | Spring WebSocket (STOMP) | package | `org.springframework.boot:spring-boot-starter-websocket` | 0.8 | 0.9 | 0.7 | |
| be.http-framework | Spring MVC | builtin | | 1.0 | | | |
| cloud.aws.s3 | Azure Blob Storage | package | `com.azure:azure-storage-blob` | 0.9 | 0.85 | 0.6 | always |
| cloud.aws.s3 | Keep AWS S3 SDK (S3-compatible storage only) | package | `software.amazon.awssdk:s3` | 0.4 | 0.7 | 0.5 | |
| cloud.aws.textract | Azure AI Document Intelligence | package | `com.azure:azure-ai-formrecognizer` | 0.85 | 0.75 | 0.55 | always |
| cloud.aws.textract | HTTP client to a Document Intelligence endpoint | custom | | 0.6 | | 0.9 | |
| cloud.aws.sqs | Azure Service Bus | package | `com.azure:azure-messaging-servicebus` | 0.85 | 0.8 | 0.55 | always |
| cloud.aws.sqs | Spring Cloud Azure Service Bus | package | `com.azure.spring:spring-cloud-azure-starter-servicebus` | 0.8 | 0.75 | 0.5 | |

S3 buckets become Blob containers (Azurite stands in for local checks); Textract maps to Document Intelligence;
SQS queues map to Service Bus queues.

## Package to capability

`express`, `fastify`, `koa`, `@nestjs/core`, `routing-controllers` be.http-framework; `zod`, `joi`, `yup`,
`class-validator`, `ajv`, `express-validator` be.validation; `axios`, `node-fetch`, `got`, `undici` be.http-client;
`helmet` be.security-headers; `cors`, `@fastify/cors` be.cors; `jsonwebtoken`, `passport-jwt`, `@nestjs/jwt`, `jose`
be.auth-jwt; `bcrypt`, `bcryptjs`, `argon2` be.password-hashing; `winston`, `pino`, `morgan` be.logging; `dayjs`,
`moment`, `date-fns` be.dates; `lodash` be.utilities; `uuid` be.uuid; `nodemailer` be.mail; `redis`, `ioredis` be.cache;
`express-rate-limit`, `@fastify/rate-limit` be.rate-limit; `@nestjs/swagger`, `swagger-ui-express`, `@fastify/swagger`
be.openapi; `multer`, `@fastify/multipart` be.file-upload; `pg`, `typeorm`, `@prisma/client`, `knex`, `sequelize`
be.persistence; `dotenv`, `@nestjs/config` be.config; `node-cron`, `@nestjs/schedule` be.scheduling; `socket.io`, `ws`
be.websocket; `@aws-sdk/client-s3`, `aws-sdk` cloud.aws.s3; `@aws-sdk/client-textract` cloud.aws.textract;
`@aws-sdk/client-sqs` cloud.aws.sqs.
