package edu.thapar.shardseek.config;

import java.net.URI;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.env.EnvironmentPostProcessor;
import org.springframework.core.env.ConfigurableEnvironment;
import org.springframework.core.env.MapPropertySource;

/** Maps platform connection URLs (DATABASE_URL/POSTGRES_URL, REDIS_URL/KV_URL) to Spring Boot properties. */
public class VercelEnvironmentPostProcessor implements EnvironmentPostProcessor {
  @Override
  public void postProcessEnvironment(ConfigurableEnvironment environment, SpringApplication application) {
    Map<String, Object> overrides = new HashMap<>();

    String explicitJdbc = environment.getProperty("SPRING_DATASOURCE_URL");
    String dbUrl = firstNonBlank(environment.getProperty("DATABASE_URL"), environment.getProperty("POSTGRES_URL"));
    if (isBlank(explicitJdbc) && !isBlank(dbUrl) && (dbUrl.startsWith("postgres://") || dbUrl.startsWith("postgresql://"))) {
      URI uri = URI.create(dbUrl);
      String hostPort = uri.getHost() + (uri.getPort() > 0 ? ":" + uri.getPort() : "");
      String path = uri.getPath() == null || uri.getPath().isBlank() ? "/postgres" : uri.getPath();
      String query = uri.getRawQuery();
      overrides.put("spring.datasource.url", "jdbc:postgresql://" + hostPort + path + (query == null ? "" : "?" + query));
      if (uri.getRawUserInfo() != null) {
        String[] parts = uri.getRawUserInfo().split(":", 2);
        overrides.put("spring.datasource.username", decode(parts[0]));
        if (parts.length > 1) {
          overrides.put("spring.datasource.password", decode(parts[1]));
        }
      }
    }

    String explicitRedis = environment.getProperty("SPRING_DATA_REDIS_URL");
    String redisUrl = firstNonBlank(environment.getProperty("REDIS_URL"), environment.getProperty("KV_URL"));
    if (isBlank(explicitRedis) && !isBlank(redisUrl)) {
      overrides.put("spring.data.redis.url", redisUrl);
    }

    if (!overrides.isEmpty()) {
      environment.getPropertySources().addFirst(new MapPropertySource("vercelPlatformOverrides", overrides));
    }
  }

  private static String firstNonBlank(String a, String b) {
    return !isBlank(a) ? a : (!isBlank(b) ? b : null);
  }

  private static boolean isBlank(String value) {
    return value == null || value.isBlank();
  }

  private static String decode(String value) {
    return URLDecoder.decode(value, StandardCharsets.UTF_8);
  }
}
