# Project Journal
Project : Distributed Search Engine

## Week 1:
- Studied the fundamental architecture of distributed search engines and how large document collections are indexed and queried efficiently.
- Learned core distributed systems concepts including microservices, horizontal scaling, load balancing, fault tolerance, data partitioning, and replication.
- Identified the major system components required for ShardSeek: ingestion, text analysis, inverted indexing, query coordination, search shards, and caching.

## Week 2:
- Studied text preprocessing pipelines, including UTF-8 decoding, case normalization, alphanumeric tokenization, and stop-word removal.
- Learned how inverted indexes map normalized terms to document posting lists and how TF-IDF and BM25 rank documents by relevance.
- Explored distributed query processing patterns such as parallel shard fan-out and Top-K result merging.

## Week 3:
- Started learning Spring Boot for backend service development, dependency injection, and REST controller design.
- Created the initial backend project structure and defined the core REST API endpoints for document upload and search.
- Documented system requirements and designed the end-to-end ingestion and query workflow.

## Week 4:
- Created the Activity Diagram illustrating the control flow for document ingestion, cache checks, shard search, and result ranking.
- Prepared the Entity-Relationship (ER) Diagram to model `documents`, `document_terms`, shard partitions, embeddings, and query entities in PostgreSQL.

## Week 5:
- Implemented the initial `TextAnalyzer` service in Spring Boot to handle lowercasing, alphanumeric token extraction, and stop-word filtering.
- Developed the initial Search Coordinator service to accept user queries and orchestrate retrieval requests.

## Week 6:
- Started implementing the Inverted Indexing module and the `document_terms` persistence schema.
- Worked on term-frequency mapping (`tf(t, d)`) between normalized terms and uploaded document UUIDs.
- Explored composite indexing on `(term, shard_id)` for fast per-shard postings lookup and retrieval.

## Week 7:
- Worked on search query preprocessing so incoming queries pass through the exact same normalization rules used during ingestion.
- Explored internal HTTP communication between the coordinator and backend shard endpoints.
- Integrated the `TextAnalyzer`, Search Coordinator, and inverted-indexing components into a unified search flow.

## Week 8:
- Created the Sequence Diagram to capture the time-ordered interactions between the user, coordinator, cache, shards, and database.
- Created the Class Diagram to represent domain entities, service abstractions, attributes, and foreign-key relationships.
- Reviewed the overall system architecture and refined the workflow before adding distributed caching and messaging.

## Week 9:
- Implemented BM25 lexical scoring (`k1 = 1.5`, `b = 0.75`) combined with 256-dimensional signed-hashing vector cosine similarity (`0.72 * BM25 + 0.28 * cos`).
- Configured synchronous transactional indexing in PostgreSQL so newly uploaded documents and term postings are immediately searchable, along with startup index-repair scanning.

## Week 10:
- Integrated Redis response caching (300-second TTL) with automatic cache-key invalidation whenever new documents are uploaded.
- Configured RabbitMQ topic exchange (`shardseek.documents`) and durable per-shard queues (`shardseek.indexer.0` through `shardseek.indexer.3`) for idempotent indexing events.

## Week 11:
- Implemented parallel scatter-gather query coordination using `CompletableFuture` across the four logical shard services (`shard-0` to `shard-3`).
- Added `max`-score deduplication by document UUID, global Top-K sorting (`1–50`), and a local shared-index fallback during container startup.

## Week 12:
- Created a 30-document multi-topic UTF-8 test corpus (`sample-documents/`) and authored the 9-case web application test suite (`ShardSeek_Test_Cases.xlsx`).
- Executed end-to-end functional validation across Docker Compose and the live web UI (`shardseek.vercel.app`), verifying all 9 test cases with status `RUN`.

## Week 13:
- Authored and compiled the Final Implementation Report (`ShardSeek_Final_Report.tex` and `.pdf`) incorporating formal BM25/vector equations, TikZ diagrams, all 9 UML/system diagrams, the Gantt chart, and test results.
- Created and exported the final 6-slide project presentation (`ShardSeek_Final_Presentation.pptx` and `.pdf`) covering Introduction, Background, Problem Statement, Your Solution, and Results.
