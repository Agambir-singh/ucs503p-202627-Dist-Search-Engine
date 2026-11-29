package edu.thapar.shardseek.service;

import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;
import org.springframework.stereotype.Component;

@Component
public class EmbeddingCodec {
  public String encode(double[] embedding) { return Arrays.stream(embedding).mapToObj(Double::toString).collect(Collectors.joining(",")); }
  public double[] decode(String encoded) { return encoded == null || encoded.isBlank() ? new double[0] : Arrays.stream(encoded.split(",")).mapToDouble(Double::parseDouble).toArray(); }

  public String encodeChunks(List<double[]> chunks) {
    return chunks.stream().map(this::encode).collect(Collectors.joining(";"));
  }

  public List<double[]> decodeChunks(String encoded) {
    if (encoded == null || encoded.isBlank()) return List.of();
    return Arrays.stream(encoded.split(";")).filter(part -> !part.isBlank()).map(this::decode).toList();
  }
}
