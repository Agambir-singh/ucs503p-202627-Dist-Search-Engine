package edu.thapar.shardseek.messaging;

import edu.thapar.shardseek.config.ShardSeekProperties;
import org.springframework.amqp.core.*;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.*;

@Configuration
@ConditionalOnProperty(name = "shardseek.queue-enabled", havingValue = "true")
public class RabbitTopology {
  public static final String EXCHANGE = "shardseek.documents";
  @Bean TopicExchange documentExchange() { return new TopicExchange(EXCHANGE, true, false); }
  @Bean
  @ConditionalOnProperty(name = "shardseek.role", havingValue = "shard")
  Queue documentQueue(ShardSeekProperties properties) { return QueueBuilder.durable("shardseek.indexer." + properties.shardId()).build(); }
  @Bean
  @ConditionalOnProperty(name = "shardseek.role", havingValue = "shard")
  Binding documentBinding(Queue documentQueue, TopicExchange documentExchange) { return BindingBuilder.bind(documentQueue).to(documentExchange).with("document.indexed"); }
}
