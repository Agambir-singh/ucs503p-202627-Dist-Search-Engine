package edu.thapar.shardseek.messaging;

import edu.thapar.shardseek.config.ShardSeekProperties;
import edu.thapar.shardseek.service.DistributedSearchService;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(name = "shardseek.role", havingValue = "shard")
public class IndexingWorker {
  private final DistributedSearchService service;
  private final ShardSeekProperties properties;
  public IndexingWorker(DistributedSearchService service, ShardSeekProperties properties) { this.service = service; this.properties = properties; }
  @RabbitListener(queues = "#{documentQueue.name}")
  public void index(DocumentIndexedEvent event) {
    if ("shard".equals(properties.role()) && event.shardId() == properties.shardId()) service.buildShardIndex(event.documentId());
  }
}
