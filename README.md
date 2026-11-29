# ShardSeek

Distributed document search engine built with **Java 21**, **Spring Boot 3.4**, **PostgreSQL**, **Redis**, **RabbitMQ**, and an **ONNX neural embedding service** (`sentence-transformers/all-MiniLM-L6-v2`).

**Live Deployment:** https://shardseek.vercel.app/

ShardSeek ingests UTF-8 text documents through a browser interface, normalizes and tokenizes content into a persistent inverted index in PostgreSQL, generates 384-dimensional chunk embeddings, caches repeated queries in Redis, and returns Top-K results ranked by a hybrid **BM25 + semantic cosine similarity** pipeline.

---

## Features

- **Document Ingestion:** Multi-file drag-and-drop upload and text indexing for UTF-8 formats (`.txt`, `.md`, `.csv`, `.json`, `.html`, `.htm`, `.xml`, `.log`).
- **Persistent Inverted Index:** Stores source documents (`documents`) and term-frequency postings (`document_terms`) in PostgreSQL with synchronous transactional indexing and startup recovery.
- **Hybrid Ranking (`0.72 * BM25 + 0.28 * Cosine`):** Combines exact keyword retrieval with `all-MiniLM-L6-v2` semantic embeddings so related concepts match while irrelevant random queries return empty results.
- **Logical Sharding & Fan-Out:** Distributes documents across 4 shard partitions (`shard-0`–`shard-3`) queried concurrently by the coordinator, which merges and deduplicates Top-K candidates.
- **Caching & Event Messaging:** Redis TTL query caching (invalidated on document ingestion) and durable per-shard RabbitMQ queues (`shardseek.indexer.0`–`3`) on the `shardseek.documents` topic exchange.
- **Web Interface:** Interactive UI for uploading documents, running queries, viewing latency/index metrics, inspecting matched snippets, and opening full document contents.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend & Search Engine** | Java 21, Spring Boot 3.4.2, Spring Data JPA |
| **Semantic Embeddings** | Python 3.11, FastAPI, ONNX Runtime (`sentence-transformers/all-MiniLM-L6-v2`) |
| **Relational Database** | PostgreSQL 16 (local Compose) / Neon Postgres (cloud) |
| **Query Cache** | Redis 7 (local Compose) / Upstash Redis (cloud) |
| **Message Broker** | RabbitMQ (`shardseek.documents` topic exchange) |
| **Browser UI** | Static HTML, CSS, and vanilla JavaScript |
| **Containerization** | Docker & Docker Compose |

---

## Data & Index Model

- **`documents` table:** Stores each uploaded document's UUID `id`, `title`, full `content`, `media_type`, `created_at`, assigned `shard_id` (`floorMod(id.hashCode(), shardCount)`), `token_count`, and serialized chunk vectors (`embedding`).
- **`document_terms` table:** Persistent inverted index storing `(document_id, term, term_frequency, shard_id)` with a unique `(document_id, term)` constraint and a composite `(term, shard_id)` index for partition-filtered BM25 lookups.
- **Redis cache key space:** Caches serialized `SearchResponse` objects under `search:v2:<normalized query>:<limit>` (`300s` default TTL) and clears cached entries whenever new documents are indexed.
- **RabbitMQ queues:** Routes `document.indexed` events to durable per-shard queues `shardseek.indexer.0` through `shardseek.indexer.3` for idempotent worker processing.

---

## Localhost Installation

### Prerequisites

- [Git](https://git-scm.com/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (with Docker Compose v2)

### Setup & Run Steps

1. **Clone the repository:**

   ```bash
   git clone https://github.com/Agambir-singh/ucs503p-202627-Dist-Search-Engine.git
   cd ucs503p-202627-Dist-Search-Engine/code/shardseek-search-engine
   ```

2. **Build and start all containers** (`postgres`, `redis`, `rabbitmq`, `embedder`, `coordinator`, and `shard-0`–`shard-3`):

   ```bash
   docker compose up --build
   ```

   *(The first build downloads Maven dependencies and pre-caches the `all-MiniLM-L6-v2` ONNX model inside the `embedder` image.)*

3. **Open the application locally:**
   - **ShardSeek Web UI:** http://localhost:8080
   - **RabbitMQ Management UI:** http://localhost:15672 (default credentials: `guest` / `guest`)

4. **Stop containers (or reset persisted data):**

   ```bash
   # Stop services while keeping PostgreSQL and Redis volumes
   docker compose down

   # Stop services and wipe all persisted documents and cache
   docker compose down -v
   ```

---

## Hybrid Ranking & Semantic Pipeline

1. **Text Normalization (`TextAnalyzer`):** Lowercases text, extracts alphanumeric tokens (`[a-z0-9][a-z0-9_-]*`), and removes common English stop words.
2. **Lexical Scoring (BM25):** Calculates per-term IDF and term-frequency scores using `k1 = 1.5` and `b = 0.75` against candidate documents in the target partition.
3. **Chunked Neural Embeddings (`NeuralEmbeddingService`):** Long documents are split into overlapping 160-word windows (stride `120`, up to `48` chunks), prefixed with the document title, and encoded via `all-MiniLM-L6-v2`. Query cosine similarity takes the maximum match across a document's chunks.
4. **Noise Filtering & Score Fusion:**
   - Semantic-only candidates must meet `similarity >= 0.33` (`SHARDSEEK_VECTOR_THRESHOLD`), allowing conceptual matches (such as `"bharat"` matching a document on `"History of India"`) while rejecting random gibberish (such as `"jkhfagj"`).
   - Final ranking score is computed as `0.72 * BM25 + 0.28 * cosine_similarity`, prioritizing exact lexical matches alongside semantic relevance.

---

## Key Configuration (`application.yml`)

| Environment Variable | Default | Purpose |
| --- | --- | --- |
| `PORT` | `8080` | HTTP server port |
| `SHARDSEEK_ROLE` | `standalone` | Node mode: `coordinator`, `shard`, or `standalone` |
| `SHARDSEEK_SHARD_ID` | `0` | Partition ID when `SHARDSEEK_ROLE=shard` |
| `SHARDSEEK_SHARD_COUNT` | `4` | Total number of logical shards |
| `SHARDSEEK_SHARD_URLS` | `""` | Comma-separated shard base URLs for coordinator fan-out |
| `SHARDSEEK_EMBEDDING_URL` | `""` | Embedder service URL (falls back to 256-d hashing if unset) |
| `SHARDSEEK_EMBEDDING_DIMENSIONS` | `384` | Vector dimensions (`384` for `all-MiniLM-L6-v2`) |
| `SHARDSEEK_VECTOR_THRESHOLD` | `0.33` | Minimum cosine similarity required for semantic matches |
| `SHARDSEEK_BM25_WEIGHT` | `0.72` | Weight for BM25 lexical score |
| `SHARDSEEK_VECTOR_WEIGHT` | `0.28` | Weight for semantic cosine similarity |
| `SHARDSEEK_CACHE_TTL_SECONDS` | `300` | Redis query cache expiration in seconds |
| `SHARDSEEK_QUEUE_ENABLED` | `false` | Enables RabbitMQ publishing and topology (`true` in Compose) |

---

## Scope & Current Limitations

- **Supported Formats:** Ingestion decodes uploaded files as UTF-8 text (`.txt`, `.md`, `.csv`, `.json`, `.html`, `.htm`, `.xml`, `.log`); binary formats such as PDF, DOCX, and images are not parsed.
- **Logical Sharding:** The four shard services execute isolated per-shard queries (`shard_id`), but back onto a shared PostgreSQL instance rather than physically separate database nodes with automatic rebalancing.
- **Static Topology:** Shard URLs are configured statically via `SHARDSEEK_SHARD_URLS` rather than dynamic service discovery.

---

## Project Layout

```text
code/shardseek-search-engine/
├── compose.yaml                 # Local multi-container stack (coordinator, 4 shards, embedder, Postgres, Redis, RabbitMQ)
├── Dockerfile                   # Spring Boot image for Docker Compose
├── Dockerfile.vercel            # Spring Boot image for Vercel Services
├── vercel.json                  # Vercel Services routing and embedder binding
├── pom.xml                      # Maven build (Java 21, Spring Boot 3.4.2)
├── embedder/
│   ├── app.py                   # FastAPI + ONNX Runtime embedding server (all-MiniLM-L6-v2)
│   ├── Dockerfile               # Embedder image for Compose
│   └── Dockerfile.vercel        # Embedder image for Vercel Services
└── src/main/
    ├── java/edu/thapar/shardseek/
    │   ├── config/              # Properties & platform env mapper
    │   ├── messaging/           # RabbitMQ topology, events, and shard listener
    │   ├── model/               # API response & document records
    │   ├── persistence/         # JPA entities and repositories
    │   ├── service/             # Search, BM25/hybrid ranking, neural & hashing embeddings
    │   └── web/                 # REST controller & error handler
    └── resources/
        ├── application.yml
        └── static/              # Browser search UI (index.html, app.js, styles.css)
```
