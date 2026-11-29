package edu.thapar.shardseek.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import edu.thapar.shardseek.config.ShardSeekProperties;
import edu.thapar.shardseek.messaging.DocumentIndexedEvent;
import edu.thapar.shardseek.messaging.RabbitTopology;
import edu.thapar.shardseek.model.*;
import edu.thapar.shardseek.persistence.*;
import jakarta.transaction.Transactional;
import java.net.URI;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.stream.Collectors;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

@Service
public class DistributedSearchService {
  private final TextAnalyzer analyzer; private final NeuralEmbeddingService embeddings; private final EmbeddingCodec codec;
  private final DocumentRepository documents; private final TermStatRepository terms; private final ShardSeekProperties properties;
  private final RabbitTemplate rabbit; private final StringRedisTemplate redis; private final ObjectMapper json;
  private final HttpClient http = HttpClient.newBuilder()
      .version(HttpClient.Version.HTTP_1_1)
      .connectTimeout(Duration.ofSeconds(2))
      .build();

  public DistributedSearchService(TextAnalyzer analyzer, NeuralEmbeddingService embeddings, EmbeddingCodec codec,
      DocumentRepository documents, TermStatRepository terms, ShardSeekProperties properties,
      RabbitTemplate rabbit, StringRedisTemplate redis, ObjectMapper json) {
    this.analyzer = analyzer; this.embeddings = embeddings; this.codec = codec; this.documents = documents;
    this.terms = terms; this.properties = properties; this.rabbit = rabbit; this.redis = redis; this.json = json;
  }

  /** Repairs documents accepted before a broker, shard, or neural embedder upgrade. */
  @EventListener(ApplicationReadyEvent.class)
  @Transactional
  public void recoverUnindexedDocuments() {
    if ("shard".equals(properties.role())) return;
    for (DocumentEntity document : documents.findAll()) {
      if (!terms.existsByDocumentId(document.getId())) buildShardIndex(document.getId());
      if (embeddings.isNeuralEnabled()) {
        List<double[]> existing = codec.decodeChunks(document.getEmbedding());
        if (existing.isEmpty() || existing.stream().anyMatch(v -> v.length != properties.embeddingDimensions())) {
          document.setEmbedding(codec.encodeChunks(embeddings.embedDocument(document.getTitle(), document.getContent())));
          documents.save(document);
        }
      }
    }
    clearCache();
  }

  @Transactional
  public IndexedDocument ingest(String title, String content, String mediaType) {
    List<String> tokens = analyzer.tokenize(title + " " + content);
    String id = UUID.randomUUID().toString(); int shard = Math.floorMod(id.hashCode(), properties.shardCount());
    DocumentEntity entity = documents.save(new DocumentEntity(id, title, content, mediaType, Instant.now(), shard, tokens.size(),
        codec.encodeChunks(embeddings.embedDocument(title, content))));
    // Index in the request transaction so an uploaded document is searchable immediately.
    // The broker event remains useful for shard notifications/retries and is idempotent below.
    buildShardIndex(id);
    if (properties.queueEnabled()) rabbit.convertAndSend(RabbitTopology.EXCHANGE, "document.indexed", new DocumentIndexedEvent(id, shard));
    clearCache(); return toModel(entity, tokens);
  }

  @Transactional
  public void buildShardIndex(String id) {
    if (terms.existsByDocumentId(id)) return;
    DocumentEntity document = documents.findById(id).orElseThrow();
    Map<String, Integer> frequencies = analyzer.tokenize(document.getTitle() + " " + document.getContent()).stream()
        .collect(Collectors.groupingBy(term -> term, Collectors.summingInt(term -> 1)));
    terms.saveAll(frequencies.entrySet().stream().map(entry -> new TermStatEntity(document, entry.getKey(), entry.getValue())).toList());
    clearCache();
  }

  @Transactional
  public SearchResponse search(String query, int limit) {
    long started = System.nanoTime(); String cacheKey = "search:v2:" + query.trim().toLowerCase(Locale.ROOT) + ":" + limit;
    SearchResponse cached = cached(cacheKey);
    if (cached != null) return new SearchResponse(query, cached.results(), elapsed(started), true);
    List<SearchResult> results = "coordinator".equals(properties.role()) && !properties.shardUrls().isEmpty() ? fanOut(query, limit) : localSearch(query, limit, null);
    SearchResponse response = new SearchResponse(query, results, elapsed(started), false); cache(cacheKey, response); return response;
  }

  @Transactional
  public SearchResponse searchShard(String query, int limit) {
    long started = System.nanoTime(); return new SearchResponse(query, localSearch(query, limit, properties.shardId()), elapsed(started), false);
  }

  private List<SearchResult> fanOut(String query, int limit) {
    List<CompletableFuture<Optional<List<SearchResult>>>> calls = properties.shardUrls().stream()
        .map(url -> CompletableFuture.supplyAsync(() -> fetchShard(url, query, limit))).toList();
    Map<String, SearchResult> merged = new HashMap<>();
    boolean anyShardResponded = false;
    for (CompletableFuture<Optional<List<SearchResult>>> call : calls) {
      Optional<List<SearchResult>> shardResults = call.join();
      if (shardResults.isPresent()) {
        anyShardResponded = true;
        for (SearchResult result : shardResults.get()) merged.merge(result.documentId(), result, (a, b) -> a.score() >= b.score() ? a : b);
      }
    }
    // The shared persistent index provides a safe coordinator fallback during shard startup.
    if (!anyShardResponded) return localSearch(query, limit, null);
    return merged.values().stream().sorted(Comparator.comparingDouble(SearchResult::score).reversed()).limit(limit).toList();
  }

  private Optional<List<SearchResult>> fetchShard(String base, String query, int limit) {
    try {
      String cleanBase = base.replaceAll("/+$", "");
      URI uri = URI.create(cleanBase + "/api/internal/search?q=" + java.net.URLEncoder.encode(query, StandardCharsets.UTF_8) + "&limit=" + limit);
      HttpResponse<String> response = http.send(HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(10)).GET().build(), HttpResponse.BodyHandlers.ofString());
      return response.statusCode() / 100 == 2 ? Optional.of(json.readValue(response.body(), SearchResponse.class).results()) : Optional.empty();
    } catch (Exception ignored) { return Optional.empty(); }
  }

  private List<SearchResult> localSearch(String query, int limit, Integer shard) {
    List<String> queryTerms = analyzer.tokenize(query); if (queryTerms.isEmpty()) return List.of();
    List<DocumentEntity> candidates = documents.findAll().stream().filter(d -> shard == null || d.getShardId() == shard).toList();
    if (candidates.isEmpty()) return List.of();
    double averageLength = candidates.stream().mapToInt(DocumentEntity::getTokenCount).average().orElse(1);
    long count = Math.max(1, candidates.size()); Map<String, Double> bm25 = new HashMap<>(); Map<String, Set<String>> matched = new HashMap<>();
    for (String term : new LinkedHashSet<>(queryTerms)) {
      List<TermStatEntity> postings = shard == null ? terms.findByTerm(term) : terms.findByTermAndShardId(term, shard);
      double idf = Math.log(1 + (count - postings.size() + .5) / (postings.size() + .5));
      for (TermStatEntity posting : postings) { DocumentEntity d = posting.getDocument(); double score = idf * (posting.getTermFrequency() * 2.5) / (posting.getTermFrequency() + 1.5 * (0.25 + .75 * d.getTokenCount() / averageLength)); bm25.merge(d.getId(), score, Double::sum); matched.computeIfAbsent(d.getId(), key -> new LinkedHashSet<>()).add(term); }
    }
    boolean neural = embeddings.isNeuralEnabled();
    if (!neural && bm25.isEmpty()) return List.of();
    double[] queryVector = embeddings.embedQuery(query);
    Map<String, Double> semantic = new HashMap<>();
    for (DocumentEntity document : candidates) {
      if (!neural && !bm25.containsKey(document.getId())) continue;
      double similarity = embeddings.maxCosine(queryVector, codec.decodeChunks(document.getEmbedding()));
      if (similarity >= properties.vectorThreshold()) semantic.put(document.getId(), similarity);
    }
    Set<String> candidateIds = new LinkedHashSet<>(bm25.keySet());
    if (neural) candidateIds.addAll(semantic.keySet());
    if (candidateIds.isEmpty()) return List.of();
    Map<String, DocumentEntity> byId = candidates.stream().collect(Collectors.toMap(DocumentEntity::getId, d -> d));
    return candidateIds.stream().map(id -> { DocumentEntity d = byId.get(id); double score = properties.bm25Weight() * bm25.getOrDefault(id, 0d) + properties.vectorWeight() * semantic.getOrDefault(id, 0d); Set<String> termsMatched = matched.getOrDefault(id, Set.of()); return new SearchResult(d.getId(), d.getTitle(), snippet(d.getContent(), termsMatched), score, termsMatched); }).sorted(Comparator.comparingDouble(SearchResult::score).reversed()).limit(limit).toList();
  }

  @Transactional
  public Optional<IndexedDocument> getDocument(String id) { return documents.findById(id).map(d -> toModel(d, analyzer.tokenize(d.getTitle() + " " + d.getContent()))); }
  public Map<String, Object> metrics() { return Map.of("nodeStatus", "online", "role", properties.role(), "shardId", properties.shardId(), "shards", properties.shardCount(), "documents", documents.count(), "terms", terms.count(), "cacheEntries", redisCount(), "indexEntries", terms.count()); }
  private IndexedDocument toModel(DocumentEntity d, List<String> tokens) { return new IndexedDocument(d.getId(), d.getTitle(), d.getContent(), d.getMediaType(), tokens, d.getCreatedAt()); }
  private String snippet(String content, Set<String> match) { String lower = content.toLowerCase(Locale.ROOT); int at = match.stream().mapToInt(lower::indexOf).filter(i -> i >= 0).findFirst().orElse(0); int start = Math.max(0, at - 90), end = Math.min(content.length(), at + 220); return (start > 0 ? "…" : "") + content.substring(start, end).replaceAll("\\s+", " ") + (end < content.length() ? "…" : ""); }
  private double elapsed(long started) { return Math.round((System.nanoTime() - started) / 10000d) / 100d; }
  private SearchResponse cached(String key) { try { String data = redis.opsForValue().get(key); return data == null ? null : json.readValue(data, SearchResponse.class); } catch (Exception ignored) { return null; } }
  private void cache(String key, SearchResponse response) { try { redis.opsForValue().set(key, json.writeValueAsString(response), Duration.ofSeconds(properties.cacheTtlSeconds())); } catch (Exception ignored) {} }
  private void clearCache() { try { Set<String> keys = redis.keys("search:v2:*"); if (keys != null && !keys.isEmpty()) redis.delete(keys); } catch (Exception ignored) {} }
  private int redisCount() { try { Set<String> keys = redis.keys("search:v2:*"); return keys == null ? 0 : keys.size(); } catch (Exception ignored) { return 0; } }
}
