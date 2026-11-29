package edu.thapar.shardseek.messaging;

public record DocumentIndexedEvent(String documentId, int shardId) {}
