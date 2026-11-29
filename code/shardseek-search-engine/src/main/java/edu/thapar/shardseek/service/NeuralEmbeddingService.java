package edu.thapar.shardseek.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import edu.thapar.shardseek.config.ShardSeekProperties;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.springframework.stereotype.Service;

/** Generates dense semantic vectors via the configured embedding service, with hashing fallback when unconfigured. */
@Service
public class NeuralEmbeddingService {
  private static final int CHUNK_WORDS = 160;
  private static final int CHUNK_STRIDE = 120;
  private static final int MAX_CHUNKS = 48;

  private final ShardSeekProperties properties;
  private final HashingEmbeddingService fallback;
  private final ObjectMapper json;
  private final HttpClient http = HttpClient.newBuilder()
      .version(HttpClient.Version.HTTP_1_1)
      .connectTimeout(Duration.ofSeconds(3))
      .build();

  public NeuralEmbeddingService(
      ShardSeekProperties properties, HashingEmbeddingService fallback, ObjectMapper json) {
    this.properties = properties;
    this.fallback = fallback;
    this.json = json;
  }

  public boolean isNeuralEnabled() {
    return !properties.embeddingUrl().isBlank();
  }

  public List<double[]> embedDocument(String title, String content) {
    if (!isNeuralEnabled()) {
      return List.of(fallback.embed(title + " " + content, properties.embeddingDimensions()));
    }
    return embedBatch(chunkDocument(title, content));
  }

  public double[] embedQuery(String query) {
    if (!isNeuralEnabled()) {
      return fallback.embed(query, properties.embeddingDimensions());
    }
    List<double[]> vectors = embedBatch(List.of(query));
    return vectors.isEmpty() ? new double[0] : vectors.getFirst();
  }

  public double maxCosine(double[] queryVector, List<double[]> docChunks) {
    double best = 0;
    for (double[] chunk : docChunks) {
      best = Math.max(best, fallback.cosine(queryVector, chunk));
    }
    return best;
  }

  private List<String> chunkDocument(String title, String content) {
    String cleanTitle = title == null ? "" : title.trim();
    String[] words = content == null ? new String[0] : content.trim().split("\\s+");
    if (words.length == 0 || (words.length == 1 && words[0].isEmpty())) {
      return List.of(cleanTitle.isEmpty() ? " " : cleanTitle);
    }
    List<String> chunks = new ArrayList<>();
    for (int start = 0; start < words.length && chunks.size() < MAX_CHUNKS; start += CHUNK_STRIDE) {
      int end = Math.min(words.length, start + CHUNK_WORDS);
      String slice = String.join(" ", java.util.Arrays.copyOfRange(words, start, end));
      chunks.add(cleanTitle.isEmpty() ? slice : cleanTitle + "\n" + slice);
      if (end == words.length) break;
    }
    return chunks;
  }

  private List<double[]> embedBatch(List<String> texts) {
    try {
      String base = properties.embeddingUrl().replaceAll("/+$", "");
      String payload = json.writeValueAsString(Map.of("texts", texts));
      HttpRequest request = HttpRequest.newBuilder(URI.create(base + "/embed"))
          .timeout(Duration.ofSeconds(15))
          .header("Content-Type", "application/json")
          .POST(HttpRequest.BodyPublishers.ofString(payload))
          .build();
      HttpResponse<String> response = http.send(request, HttpResponse.BodyHandlers.ofString());
      if (response.statusCode() / 100 != 2) {
        throw new IllegalStateException("Embedding service returned HTTP " + response.statusCode());
      }
      EmbedResponse parsed = json.readValue(response.body(), EmbedResponse.class);
      return parsed.embeddings() == null ? List.of() : parsed.embeddings();
    } catch (IllegalStateException ex) {
      throw ex;
    } catch (Exception ex) {
      throw new IllegalStateException("Failed to call embedding service", ex);
    }
  }

  private record EmbedResponse(List<double[]> embeddings) {}
}
