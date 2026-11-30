# Project Journal
**Project:** Distributed Search Engine (ShardSeek)

## Week 1: Project Finalization and Initial Requirements Configuration
Focused on finalizing the project scope and setting up the foundational specifications for the Distributed Search Engine:
- Evaluated and finalized the core project topic—building **ShardSeek**, a distributed document search engine supporting full-text ingestion, inverted indexing, and relevance-based ranking.
- Configured and documented the initial functional and non-functional requirements, covering document upload formats, query execution flow, persistence expectations, and modular service boundaries.
- Aligned with the team on repository conventions, milestone deliverables, and overall system goals for the semester.

## Week 2: Java Fundamentals and Initial Project Proposal Update
Focused on strengthening Java programming skills required for backend development and refining early project documentation:
- Studied core Java concepts including syntax, object-oriented design, classes, objects, interfaces, and collection handling needed for implementing search and indexing modules.
- Revised and updated the initial project proposal to clearly define the problem statement, proposed distributed architecture, system scope, and evaluation parameters.
- Cross-checked proposed deliverables against course guidelines to ensure clarity and completeness.

## Week 3: Inverted Indexing Concepts and Project Journaling
Focused on core information-retrieval concepts and establishing structured weekly documentation:
- Studied how inverted indexes map normalized terms to document postings and term frequencies, enabling fast lexical lookup compared to full-text scans.
- Explored text preprocessing steps—including tokenization, case normalization, and stop-word filtering—and how they feed into BM25 scoring.
- Initiated and structured the weekly project journal to systematically track technical progress, design decisions, and deliverables across the project lifecycle.

## Week 4: Use Case Modeling and Project Directory Organization
Focused on behavioral modeling of user-system interactions and cleaning up the repository layout:
- Designed and created the **Use Case Diagram**, capturing primary actors (End User and System Admin / Content Source) and core workflows such as document ingestion, parallel shard search, ranked result viewing, and cluster management.
- Audited and reorganized the project directory structure to separate documentation, diagrams, source code, journals, and stage-wise reports into clean, maintainable folders.
- Verified consistency between documented use cases and the planned API endpoints.

## Week 5: GitHub Pages Update and Project Proposal Refinement
Focused on updating public-facing project documentation and improving the proposal document:
- Updated the GitHub Pages site (`/docs`) to present an accurate overview of the Distributed Search Engine, its architecture, and available documentation.
- Revised the project proposal document further to incorporate updated system workflows, clearer diagram explanations, and refined scope definitions.
- Reviewed documentation links and formatting to ensure easy navigation for reviewers.

## Week 6: Domain Models, Persistence Layer Review, and Application Setup
Focused on core data modeling and configuring the backend persistence entry point:
- Designed and created the foundational domain models representing stored documents, extracted terms, and indexing metadata.
- Reviewed the persistence layer design—mapping entities, primary/foreign keys, and term-frequency storage—and updated the main Spring Boot entry point (`Application.java`) and configuration accordingly.
- Verified that database initialization and entity mappings aligned cleanly with the ingestion and search workflows.

## Week 7: Prototype Report Authoring and Codebase Integration
Focused on documenting the working prototype and maintaining repository health across team contributions:
- Authored and expanded sections of the **Prototype Stage Report**, documenting system architecture, ingestion pipelines, inverted indexing, and initial BM25 search behavior.
- Reviewed the `code` directory across modules to check coding consistency, package structure, and integration readiness between components.
- Identified and resolved merge conflicts across team branches, ensuring all recent backend and documentation updates integrated without regressions.

## Week 8: Proposal Corrections and Swimlane Diagram Design
Focused on polishing proposal artifacts and modeling cross-component workflow responsibilities:
- Reviewed the project proposal end-to-end and applied targeted corrections to improve technical accuracy, phrasing, and alignment with the implemented design.
- Designed and added the **Swimlane Diagram**, partitioning end-to-end search and indexing responsibilities cleanly across the User, Coordinator, Cache, Search Shards, Ranking Module, and Indexer/Storage layers.
- Verified that handoffs between synchronous query execution and background indexing paths were clearly depicted.

## Week 9: Collaboration Modeling, Prototype Report Corrections, and Docker Exploration
Focused on structural runtime interactions, report accuracy, and containerization planning:
- Created and added the **Collaboration Diagram** to highlight numbered runtime message flows across collaborating components during query lookup, cache misses, shard scatter-gather, ranking, and document ingestion.
- Reviewed the prototype report carefully and corrected inconsistencies across architecture descriptions, component names, and formatting.
- Explored **Docker** and **Docker Compose** setups to plan isolated, reproducible container environments for running the search coordinator alongside multiple distributed shard nodes.

## Week 10: GitHub Pages Live Link, PostgreSQL Migration, and Diagram Refinement
Focused on upgrading persistent storage, updating project pages, and refining system diagrams:
- Updated the GitHub Pages site to integrate the live deployed application link and refreshed project overview details.
- Migrated the database persistence layer from embedded **H2** to **PostgreSQL**, enabling durable, shared relational storage across services with proper schema and term-index persistence.
- Refined and updated the **Swimlane Diagram** to reflect the finalized cache, shard search, and storage interactions accurately.

## Week 11: Embedding Model Integration and Final Codebase Review
Focused on semantic vector search integration and thorough backend quality review:
- Integrated the `all-MiniLM-L6-v2` embedding model for generating dense semantic vector representations of documents and queries to complement lexical BM25 retrieval.
- Reviewed the complete final codebase—checking controller endpoints, coordinator shard fan-out, Redis caching logic, hybrid score merging, and error handling—to ensure stability and clean behavior.
- Validated that lexical and vector scoring paths worked cohesively within the hybrid ranking pipeline.

## Week 12: Vercel Deployment, Test Case Validation, and Final README
Focused on production deployment, systematic functional testing, and repository documentation:
- Configured and deployed the ShardSeek application to **Vercel**, verifying environment configuration, live search responsiveness, and end-to-end document ingestion and retrieval.
- Reviewed and validated the functional test cases covering document ingestion, exact and case-normalized keyword search, semantic retrieval, document viewing, query caching, and input validation.
- Authored and added the final root `README.md`, consolidating project architecture, tech stack details, local Docker Compose setup instructions, API endpoints, and deployment links.

## Week 13: Prototype LaTeX Archival and Final Report & Presentation Review
Focused on finalizing academic deliverables and performing pre-submission verification:
- Uploaded the missing `.tex` source file for the prototype stage report (`ShardSeek_Prototype_Report.tex`), ensuring complete reproducible LaTeX documentation in the repository.
- Conducted a comprehensive review of the **Final Project Report** and **Final Presentation**, checking technical accuracy, system diagrams, test summaries, formatting, and layout consistency.
- Verified alignment across all submitted artifacts—codebase, diagrams, reports, presentations, and weekly journals—ahead of final project evaluation.


