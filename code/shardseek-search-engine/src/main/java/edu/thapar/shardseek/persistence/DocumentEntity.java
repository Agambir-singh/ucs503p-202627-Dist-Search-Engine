package edu.thapar.shardseek.persistence;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "documents", indexes = @Index(name = "documents_shard_idx", columnList = "shard_id"))
public class DocumentEntity {
  @Id private String id;

  @Column(nullable = false)
  private String title;

  @Lob
  @Column(nullable = false)
  private String content;

  @Column(nullable = false)
  private String mediaType;

  @Column(nullable = false)
  private Instant createdAt;

  @Column(nullable = false)
  private int shardId;

  @Column(nullable = false)
  private int tokenCount;

  @Lob
  @Column(nullable = false)
  private String embedding;

  protected DocumentEntity() {}

  /** Compatibility constructor for legacy local records. */
  public DocumentEntity(String id, String title, String content, String mediaType, Instant createdAt) {
    this(id, title, content, mediaType, createdAt, 0, 0, "");
  }

  public DocumentEntity(
      String id, String title, String content, String mediaType, Instant createdAt,
      int shardId, int tokenCount, String embedding) {
    this.id = id;
    this.title = title;
    this.content = content;
    this.mediaType = mediaType;
    this.createdAt = createdAt;
    this.shardId = shardId;
    this.tokenCount = tokenCount;
    this.embedding = embedding;
  }

  public String getId() {
    return id;
  }

  public String getTitle() {
    return title;
  }

  public String getContent() {
    return content;
  }

  public String getMediaType() {
    return mediaType;
  }

  public Instant getCreatedAt() {
    return createdAt;
  }

  public int getShardId() { return shardId; }
  public int getTokenCount() { return tokenCount; }
  public String getEmbedding() { return embedding; }
  public void setEmbedding(String embedding) { this.embedding = embedding; }
}
