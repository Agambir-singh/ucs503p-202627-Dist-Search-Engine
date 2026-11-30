# Project Journal
**Project: Distributed Search Engine**

## Week 1 — Understanding the Project Requirements
- Studied and understood the requirements and objectives of the proposed Distributed Search Engine project. The project aims to build a scalable search platform capable of indexing, processing, and retrieving information from large document collections.
- Learned about the main requirements and concepts involved in the project, including:
- Distributed search architecture
- Inverted indexing
- Relevance-based ranking
- Caching
- Fault tolerance and scalability
- Microservices-based architecture


## Week 2 — Learning Spring Boot
- Started learning Spring Boot, which will be used to develop the backend microservices and Search API for the project.
- Studied how REST APIs are structured in Spring Boot, how services communicate with each other, and how it can be used to develop the query coordinator, indexing service, and search shard components of the search engine.


## Week 3 — Preparing the Project Presentation
- Prepared the project presentation (PPT) summarizing the problem statement, proposed architecture, and evaluation criteria of the Distributed Search Engine.
- The presentation helped organize the project's key ideas into a clear, structured overview for explaining the system to others.


## Week 4 — Preparing the Dataflow Diagram
- Prepared the Dataflow Diagram (DFD) for the project after studying the project requirements and workflow.
The diagram was created at three levels:
- **Level 0** — a context diagram showing the system's interaction with the User and Content Source.
- **Level 1** — detailed flows for the indexing pipeline (document ingestion → indexing → inverted index) and the query pipeline (query → coordinator → cache check → shards → ranking → results).
- **Level 2** — internal breakdowns of the ingestion process, shard-level query handling, and the ranking module's hybrid scoring.


## Week 5 — Prototype Report and Proposal Update
- Prepared the Prototype Report for the project, documenting the design and implementation of the working backend prototype  built so far.
The report covers:
- The problem statement and project objectives for the search engine prototype.
- The system architecture, including the Client Web UI, the REST API layer, the SearchCoordinator, and the H2-backed persistence layer.
- The document ingestion and indexing pipeline, showing how uploaded documents are tokenized, filtered, and converted into an inverted index.
- The BM25-based search and ranking engine, including how queries are scored, cached, and returned as ranked results.
- Testing methodology and performance metrics collected from the prototype.
- Key findings, current limitations, and planned work for the next phase of the project.
- I also updated the original project proposal to improve its readability and presentation. The Data Flow Diagram and Use Case Diagram   sections were removed, as the proposal had become too text-heavy and repetitive with the diagrams already covered in more detail       elsewhere.


## Week 6 — Tech Stack Selection, Core Development, and Code Integration
- Researched and learned the specific tech stack used in the project (Java, REST APIs, and an H2-backed persistence layer) and identified the most suitable technologies for each part of the system.
- Reviewed the storage layer and set up the application entry point accordingly.
- Reviewed the overall code directory and resolved merge conflicts so all contributions fit together cleanly.

Understanding the stack and picking the right tools early made development smoother, and resolving conflicts early helps avoid integration problems in later weeks.


## Week 7 — Architecture Refinements
- Made minor changes to the system architecture to improve how the components fit together.
- Updated the related documentation so it matches the revised design.
- Keeping the architecture and documentation in sync helps avoid confusion as the project moves toward deployment.


## Week 8 — Deployment Planning and Diagram Updates
- Added a deployment diagram showing how the different components of the system will be set up and run.
- Corrected the activity diagram so it accurately reflects the workflow of the system.
- Explored Docker for deploying the shards in isolated, reproducible environments.


## Week 9 — Testing and Documentation Updates
- Explored different test scenarios for verifying system functionality.
- Verified test cases against the expected system behaviour.
- Uploaded the missing DFD draw.io file.
- Updated the Collaboration Diagram with the required changes.
- Reviewed diagrams for consistency with the system workflow.

  
## Week 10 — Implementation Review and Documentation Updates
- Reviewed the existing system implementation and identified areas for improvement.
- Checked the integration of different system components.
- Reviewed the project architecture and updated related documentation.
- Discussed pending development tasks and improvements with group members.


  
## Week 11 — Parallel Query Processing
- Implemented parallel query processing using CompletableFuture across four logical shards.
- Added document deduplication using UUID and maximum-score selection.
- Implemented global Top-K sorting (1–50) for search results.
- Added a local shared-index fallback during container startup.

  
## Week 12 — Testing and System Validation
- Created a 30-document multi-topic UTF-8 test corpus.
- Prepared the 9-case web application test suite (ShardSeek_Test_Cases.xlsx).
- Performed end-to-end testing using Docker Compose and the live web application.
- Verified all 9 test cases successfully with status RUN.

  
## Week 13 — Final Report and Presentation
- Prepared and compiled the Final Implementation Report (.tex and .pdf).
- Added BM25/vector equations, TikZ diagrams, 9 UML/system diagrams, Gantt chart, and test results.
- Created the final 6-slide project presentation (.pptx and .pdf).
- Reviewed and finalised the report and presentation collaboratively with group members.
