package edu.thapar.shardseek.persistence;

import jakarta.persistence.*;

@Entity
@Table(name = "document_terms", uniqueConstraints = @UniqueConstraint(columnNames = {"document_id", "term"}),
    indexes = {@Index(name = "terms_term_shard_idx", columnList = "term,shard_id"),
        @Index(name = "terms_document_idx", columnList = "document_id")})
public class TermStatEntity {
  @Id
  @GeneratedValue(strategy = GenerationType.IDENTITY)
  private Long id;

  @ManyToOne(optional = false, fetch = FetchType.EAGER)
  @JoinColumn(name = "document_id")
  private DocumentEntity document;

  @Column(nullable = false)
  private String term;

  @Column(nullable = false)
  private int termFrequency;

  @Column(nullable = false)
  private int shardId;

  protected TermStatEntity() {}

  public TermStatEntity(DocumentEntity document, String term, int termFrequency) {
    this.document = document;
    this.term = term;
    this.termFrequency = termFrequency;
    this.shardId = document.getShardId();
  }

  public DocumentEntity getDocument() {
    return document;
  }

  public String getTerm() {
    return term;
  }

  public int getTermFrequency() {
    return termFrequency;
  }

  public int getShardId() { return shardId; }
}
