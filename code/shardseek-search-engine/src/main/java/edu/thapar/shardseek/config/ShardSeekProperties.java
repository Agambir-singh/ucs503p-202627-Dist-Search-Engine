package edu.thapar.shardseek.config;

import java.util.List;
import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties("shardseek")
public record ShardSeekProperties(
    String role,
    int shardId,
    int shardCount,
    int embeddingDimensions,
    double bm25Weight,
    double vectorWeight,
    long cacheTtlSeconds,
    boolean queueEnabled,
    List<String> shardUrls,
    String embeddingUrl,
    double vectorThreshold) {
  public ShardSeekProperties {
    role = role == null ? "standalone" : role;
    shardCount = Math.max(1, shardCount);
    embeddingDimensions = Math.max(16, embeddingDimensions);
    shardUrls = shardUrls == null ? List.of() : shardUrls;
    embeddingUrl = embeddingUrl == null ? "" : embeddingUrl.trim();
    vectorThreshold = vectorThreshold <= 0 ? 0.33 : vectorThreshold;
  }
}
