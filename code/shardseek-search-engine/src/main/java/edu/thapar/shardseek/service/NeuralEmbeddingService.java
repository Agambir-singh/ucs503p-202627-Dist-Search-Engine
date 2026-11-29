package edu.thapar.shardseek.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import edu.thapar.shardseek.config.ShardSeekProperties;
import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.net.Socket;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyStore;
import java.security.cert.Certificate;
import java.security.cert.CertificateException;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLEngine;
import javax.net.ssl.TrustManager;
import javax.net.ssl.TrustManagerFactory;
import javax.net.ssl.X509ExtendedTrustManager;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/** Generates dense semantic vectors via the configured embedding service, with hashing fallback when unconfigured. */
@Service
public class NeuralEmbeddingService {
  private static final Logger log = LoggerFactory.getLogger(NeuralEmbeddingService.class);
  private static final int CHUNK_WORDS = 160;
  private static final int CHUNK_STRIDE = 120;
  private static final int MAX_CHUNKS = 48;

  private final ShardSeekProperties properties;
  private final HashingEmbeddingService fallback;
  private final ObjectMapper json;
  private final HttpClient http;

  public NeuralEmbeddingService(
      ShardSeekProperties properties, HashingEmbeddingService fallback, ObjectMapper json) {
    this.properties = properties;
    this.fallback = fallback;
    this.json = json;
    this.http = HttpClient.newBuilder()
        .version(HttpClient.Version.HTTP_1_1)
        .connectTimeout(Duration.ofSeconds(10))
        .sslContext(buildSslContext())
        .build();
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
      String slice = String.join(" ", Arrays.copyOfRange(words, start, end));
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
          .timeout(Duration.ofSeconds(30))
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

  /** Builds an SSLContext trusting both the JVM default cacerts and OS/platform CA bundles. */
  private static SSLContext buildSslContext() {
    try {
      TrustManagerFactory defaultTmf = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
      defaultTmf.init((KeyStore) null);
      X509ExtendedTrustManager jvmTrust = firstX509TrustManager(defaultTmf.getTrustManagers());

      KeyStore osStore = KeyStore.getInstance(KeyStore.getDefaultType());
      osStore.load(null, null);
      CertificateFactory cf = CertificateFactory.getInstance("X.509");
      int loaded = 0;

      Set<Path> caPaths = new LinkedHashSet<>();
      for (String env : List.of("SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE")) {
        String val = System.getenv(env);
        if (val != null && !val.isBlank()) caPaths.add(Path.of(val.trim()));
      }
      caPaths.add(Path.of("/etc/ssl/certs/ca-certificates.crt"));
      caPaths.add(Path.of("/etc/pki/tls/certs/ca-bundle.crt"));
      Path extraDir = Path.of("/usr/local/share/ca-certificates");
      if (Files.isDirectory(extraDir)) {
        try (var stream = Files.list(extraDir)) {
          stream.filter(Files::isRegularFile).forEach(caPaths::add);
        }
      }

      for (Path path : caPaths) {
        if (!Files.isRegularFile(path)) continue;
        try (InputStream in = new ByteArrayInputStream(Files.readAllBytes(path))) {
          for (Certificate cert : cf.generateCertificates(in)) {
            osStore.setCertificateEntry("os-ca-" + (++loaded), cert);
          }
        } catch (Exception ex) {
          log.debug("Skipping CA file {}: {}", path, ex.getMessage());
        }
      }
      log.info("Initialized embedding SSLContext with {} OS/platform CA certs", loaded);

      if (loaded == 0) {
        return SSLContext.getDefault();
      }

      TrustManagerFactory osTmf = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
      osTmf.init(osStore);
      X509ExtendedTrustManager osTrust = firstX509TrustManager(osTmf.getTrustManagers());

      X509ExtendedTrustManager combined = new X509ExtendedTrustManager() {
        @Override public void checkClientTrusted(X509Certificate[] chain, String authType) throws CertificateException {
          try { jvmTrust.checkClientTrusted(chain, authType); } catch (CertificateException ex) { osTrust.checkClientTrusted(chain, authType); }
        }
        @Override public void checkServerTrusted(X509Certificate[] chain, String authType) throws CertificateException {
          try { jvmTrust.checkServerTrusted(chain, authType); } catch (CertificateException ex) { osTrust.checkServerTrusted(chain, authType); }
        }
        @Override public void checkClientTrusted(X509Certificate[] chain, String authType, Socket socket) throws CertificateException {
          try { jvmTrust.checkClientTrusted(chain, authType, socket); } catch (CertificateException ex) { osTrust.checkClientTrusted(chain, authType, socket); }
        }
        @Override public void checkServerTrusted(X509Certificate[] chain, String authType, Socket socket) throws CertificateException {
          try { jvmTrust.checkServerTrusted(chain, authType, socket); } catch (CertificateException ex) { osTrust.checkServerTrusted(chain, authType, socket); }
        }
        @Override public void checkClientTrusted(X509Certificate[] chain, String authType, SSLEngine engine) throws CertificateException {
          try { jvmTrust.checkClientTrusted(chain, authType, engine); } catch (CertificateException ex) { osTrust.checkClientTrusted(chain, authType, engine); }
        }
        @Override public void checkServerTrusted(X509Certificate[] chain, String authType, SSLEngine engine) throws CertificateException {
          try { jvmTrust.checkServerTrusted(chain, authType, engine); } catch (CertificateException ex) { osTrust.checkServerTrusted(chain, authType, engine); }
        }
        @Override public X509Certificate[] getAcceptedIssuers() {
          List<X509Certificate> all = new ArrayList<>();
          all.addAll(Arrays.asList(jvmTrust.getAcceptedIssuers()));
          all.addAll(Arrays.asList(osTrust.getAcceptedIssuers()));
          return all.toArray(X509Certificate[]::new);
        }
      };

      SSLContext ctx = SSLContext.getInstance("TLS");
      ctx.init(null, new TrustManager[] { combined }, null);
      return ctx;
    } catch (Exception ex) {
      throw new IllegalStateException("Failed to initialize SSLContext", ex);
    }
  }

  private static X509ExtendedTrustManager firstX509TrustManager(TrustManager[] managers) {
    for (TrustManager tm : managers) {
      if (tm instanceof X509ExtendedTrustManager x509) return x509;
    }
    throw new IllegalStateException("No X509ExtendedTrustManager found");
  }

  private record EmbedResponse(List<double[]> embeddings) {}
}
