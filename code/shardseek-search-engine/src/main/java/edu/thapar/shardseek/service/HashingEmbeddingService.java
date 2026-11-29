package edu.thapar.shardseek.service;

import java.util.List;
import org.springframework.stereotype.Service;

@Service
public class HashingEmbeddingService {
  private final TextAnalyzer analyzer;
  public HashingEmbeddingService(TextAnalyzer analyzer) { this.analyzer = analyzer; }
  public double[] embed(String text, int dimensions) {
    double[] vector = new double[dimensions];
    List<String> tokens = analyzer.tokenize(text);
    for (String token : tokens) { int bucket = Math.floorMod(token.hashCode(), dimensions); vector[bucket] += (token.hashCode() & 1) == 0 ? 1d : -1d; }
    double sum = 0; for (double value : vector) sum += value * value;
    if (sum > 0) { double length = Math.sqrt(sum); for (int i = 0; i < vector.length; i++) vector[i] /= length; }
    return vector;
  }
  public double cosine(double[] a, double[] b) {
    if (a.length == 0 || a.length != b.length) return 0;
    double dot = 0, aNorm = 0, bNorm = 0;
    for (int i = 0; i < a.length; i++) { dot += a[i] * b[i]; aNorm += a[i] * a[i]; bNorm += b[i] * b[i]; }
    return aNorm == 0 || bNorm == 0 ? 0 : dot / Math.sqrt(aNorm * bNorm);
  }
}
