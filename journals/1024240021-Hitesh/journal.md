# Project Journal
Project : Distributed Search Engine

## Week 1:
- Studied the basic architecture of distributed search engines.
- Learned about microservices, horizontal scaling, load balancing, fault tolerance, partitioning, and replication.
- Identified the major system components.

## Week 2:
- Studied tokenization, text preprocessing, and stop-word removal.
- Learned about inverted indexing and TF-IDF ranking.
- Explored distributed query processing.

## Week 3:
- Started learning Spring Boot for backend development.
- Created the initial backend structure and REST APIs.
- Identified system requirements and designed the project workflow.

## Week 4:
- Created the Activity Diagram for document processing and search workflows.
- Prepared the ER Diagram to represent entities and their relationships.

## Week 5:
- Implemented the initial Text Analyzer Service using Spring Boot.
- Added tokenization, normalization, and stop-word removal.
- Developed the initial Search Coordinator Service.

## Week 6:
- Started implementing the Inverted Indexing Module.
- Worked on term-to-document mapping.
- Explored efficient storage and retrieval of indexed terms.

## Week 7:
- Worked on search query preprocessing.
- Explored REST API communication between backend services.
- Worked on integrating the Text Analyzer, Search Coordinator, and indexing components.

## Week 8:
- Created the Sequence Diagram to represent interactions between system components.
- Created the Class Diagram to represent classes, attributes, methods, and relationships.
- Reviewed the system architecture and refined the overall workflow.
## Week 9:
- Implemented BM25 + 256-D vector hybrid ranking and synchronous indexing in PostgreSQL.
- Integrated Redis caching (300s TTL, cleared on upload) and RabbitMQ idempotent shard queues.
- Added parallel `CompletableFuture` scatter-gather coordination and Top-K merging across the 4 logical shards.
- Prepared the sample document corpus and 9-case web application test suite (`ShardSeek_Test_Cases.xlsx`).

## Week 10:
- Verified all 9 test cases end-to-end on Docker Compose and the live web UI (`Status: RUN`).
- Worked on the Final Implementation Report (`ShardSeek_Final_Report.tex` / `.pdf`) with all UML diagrams, equations, Gantt chart, and test results.
- Worked on the final 6-slide project presentation (`ShardSeek_Final_Presentation.pptx` / `.pdf`).
