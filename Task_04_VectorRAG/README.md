# Task 4 — Vector RAG Implementation

## 1. Objective

Implement a Vector-based Retrieval-Augmented Generation (Vector RAG) pipeline using ChromaDB to retrieve relevant historical Terms of Service (ToS) evidence through semantic similarity.

The pipeline uses the same canonical dataset and shared generation components as GraphRAG, providing a vector-based baseline for comparative evaluation.

## 2. Input Data & Code Reuse

| Input | Purpose |
| --- | --- |
| Task 1 canonical evidence | Provides original PDF text, reviewer annotations, evaluation scores, criterion definitions, and source identifiers. |
| Task 3 Python package | Provides shared data processing, embeddings, platform linking, context preparation, and answer generation functions. |

All seven upstream Python modules were checked against their SHA-256 fingerprints before reuse.

The same embedding model, development LLM, generation prompt, and evidence limit are maintained across both systems.

Vector RAG does not execute the GraphRAG retrieval module or require a Neo4j connection.

## 3. Vector RAG Pipeline

The implementation consists of two phases: persistent vector index construction and question answering.

```mermaid
flowchart TD
    subgraph A["Phase A - Index Building"]
        A1["Canonical Evidence"] --> A2["Text Chunking"]
        A2 --> A3["Vector Corpus"]
        A3 --> A4["E5 Embeddings"]
        A4 --> A5["ChromaDB Index"]
    end

    subgraph B["Phase B - Question Answering"]
        B1["User Question"] --> B2["Platform Linking"]
        B2 --> B3["Query Embedding"]
        B3 --> B4["Similarity Search"]
        B4 --> B5["Top-5 Evidence"]
        B5 --> B6["Shared Generator"]
        B6 --> B7["Answer Validation"]
        B7 --> B8["Final Response"]
    end

    A5 --> B4
```

## 4. Phase A — Vector Index Building

### Stage 1 — Corpus Construction

The `build_corpus()` function converts four types of source evidence into searchable text records.

| Evidence Type | Source Records | Vector Records |
| --- | ---: | ---: |
| Original PDF pages | 1,590 | 5,630 |
| Reviewer annotations | 5,887 | 6,089 |
| Platform–criterion score positions | 2,400 | 2,400 |
| Criterion-specific score definitions | 72 | 72 |
| **Total** | | **14,191** |

Each vector record contains searchable text, a unique record ID, and source metadata.

### Stage 2 — Text Chunking

Long PDF passages and reviewer text anchors are divided into smaller, overlapping chunks.

| Parameter | Value |
| --- | --- |
| Chunk size | 180 words |
| Chunk overlap | 35 words |
| Chunking method | Sliding word window |

The overlap preserves some surrounding context when contractual passages cross chunk boundaries. The final chunk may contain fewer than 180 words.

#### Source Coverage

- **PDF evidence:** 1,585 of the 1,590 platform-mapped PDF pages contain extractable text. Five empty pages were excluded from vectorisation. The remaining pages produced 5,630 chunks.
- **Reviewer evidence:** All 5,887 reviewer annotations were retained. Longer anchored passages were divided into multiple chunks, producing 6,089 records. The original reviewer comment remains associated with each corresponding chunk.
- **Structured scores:** All 2,400 platform–criterion positions were preserved, including 255 missing scores.
- **Score definitions:** All 72 criterion-specific score meanings were retained as individual searchable records.

The number of vector records represents searchable evidence entries, not the number of original documents or unique contractual clauses.

**Key functions:** `build_corpus()`, `chunk_words()`

**Purpose:** Convert heterogeneous source evidence into a consistent searchable corpus while preserving source identity.

### Stage 3 — Embedding & ChromaDB Storage

Each corpus record is converted into a numerical vector using the shared multilingual E5 embedding model.

| Configuration | Value |
| --- | --- |
| Embedding model | `intfloat/multilingual-e5-small` |
| Embedding dimensions | 384 |
| Vector database | ChromaDB 1.5.9 |
| Distance metric | Cosine |
| Indexing batch size | 192 records |
| Storage | Persistent local index |

Each ChromaDB record stores:

| Component | Contents |
| --- | --- |
| ID | Unique searchable record identifier |
| Embedding | 384-dimensional numerical representation |
| Document | Searchable source text |
| Metadata | Evidence type, platform ID, source ID, document path, and applicable page, reviewer, or criterion information |

The `build_index()` function generates embeddings and inserts the records into ChromaDB using batched `upsert()` operations.

Existing record IDs are checked before embedding, allowing an existing collection to be reused without unnecessarily regenerating vectors.

**Key functions:** `embed_passages()`, `build_index()`

**Purpose:** Enable efficient semantic retrieval through a persistent, reusable vector database.

### Stage 4 — Index Verification

After construction, the stored collection is checked against the original corpus.

| Verification | Result |
| --- | --- |
| Expected vector records | 14,191 |
| Stored vector records | 14,191 |
| Unique record IDs | Verified |
| Corpus fingerprint | Matched |
| Embedding model configuration | Matched |
| Stored source text and metadata | Matched against corpus |
| Initial collection size | 0 |
| Newly embedded records | 14,191 |

The recorded execution represents a fresh population of an initially empty collection.

**Key function:** `verify_index()`

**Purpose:** Confirm that the persistent index contains the intended evidence without missing or substituted records.

### Index Construction Cost

| Operation | Measured Time |
| --- | ---: |
| Corpus preparation | 1.06 s |
| Encoder setup | 8.21 s |
| Embedding generation | 68.16 s |
| Vector insertion | 23.34 s |
| Index verification | 1.43 s |
| **Total measured construction time** | **102.54 s** |

The total includes collection setup and indexing-loop overhead. Dependency installation, upstream data loading, answer generation, and result packaging are excluded.

Detailed measurements are available in [vector_build_timings.csv](results/vector_build_timings.csv).

## 5. Phase B — Question Answering

### Stage 1 — Platform Linking & Query Embedding

The shared platform-linking function identifies platform names mentioned in the question.

The question is then converted into a 384-dimensional query embedding using the same multilingual E5 model used during index construction.

**Key functions:** `link_platforms()`, `embed_query()`

**Purpose:** Represent the question in the same semantic vector space as the stored evidence.

### Stage 2 — Metadata-Filtered Similarity Search

The `VectorRetriever.retrieve()` method performs the main retrieval operation.

When a platform is identified, ChromaDB searches only records associated with that platform. For questions without an identified platform, the entire collection is searched.

```python
result = self.collection.query(
    query_embeddings=[query],
    n_results=TOP_K,
    where=where,
    include=["documents", "metadatas", "distances"]
)
```

For questions involving multiple platforms, separate searches are performed for up to three linked platforms.

Unlike GraphRAG, the final Vector RAG baseline does not use explicit criterion linking or graph traversal.

**Purpose:** Retrieve semantically relevant evidence while reducing unrelated platform results.

### Stage 3 — Evidence Ranking & Selection

Retrieved candidates are merged and sorted by cosine distance.

A smaller cosine distance indicates greater semantic similarity between the question and the stored evidence.

| Retrieval Setting | Value |
| --- | --- |
| Maximum platforms searched | 3 |
| Results requested per search | 5 |
| Ranking | Ascending cosine distance |
| Final evidence limit | 5 records |

The five highest-ranked records are passed to the shared generation framework with their original source identifiers.

**Key method:** `VectorRetriever.retrieve()`

**Purpose:** Provide the most relevant available evidence within the common retrieval budget.

### Stage 4 — Answer Generation & Validation

Vector RAG reuses the generation components implemented in Task 3.

| Shared Component | Configuration |
| --- | --- |
| Development LLM | `Qwen/Qwen3-4B-Instruct-2507` |
| Decoding | Greedy |
| Combined prompt and generation budget | 4,096 tokens |
| Maximum generated tokens | 384 |
| Response format | JSON with answer, citations, and refusal status |

The same context preparation, evidence-grounding prompt, response parser, and citation validation functions are used.

This separates differences in retrieval behaviour from differences introduced by the answer-generation framework.

## 6. Development Testing & Outcomes

### Historical Spotify Refund Policy

**Question:** What do the historical Spotify terms say about refunds?

The system retrieved five reviewer annotation records, including evidence concerning refund restrictions and Spotify Card terms.

**Generated answer:**

> The historical Spotify Terms of Service state that Spotify will not refund any amounts that you have already paid, except as expressly provided in these Terms [E1]. This is also noted in another annotation that identifies the clause as an 'unfair term' under EU directive regulations [E2].

| Development Check | Outcome |
| --- | --- |
| Evidence retrieved | 5 records |
| Evidence cited | E1 and E2 |
| Citation-ID validation | Passed |
| Structured response parsing | Successful |
| Refund statement | Supported by retrieved evidence |

The reference to an unfair term reflects a reviewer annotation, not an independently verified legal conclusion.

Some retrieved records were less relevant to the refund question, demonstrating that semantic similarity does not guarantee precise evidence selection.

The complete development output is available in [task4_development.json](results/task4_development.json).

This is a development smoke test, not a formal benchmark result.

## 7. Final Baseline & Architectural Differences

The final Vector RAG baseline uses ChromaDB with cosine similarity and platform metadata filtering.

Optional Qdrant and hybrid dense–lexical retrieval functions are included in the source code but were not executed in the final notebook run.

| Component | GraphRAG | Vector RAG |
| --- | --- | --- |
| Database | Neo4j Aura | ChromaDB |
| Retrieval | Graph traversal, full-text search, and semantic ranking | Vector similarity with metadata filtering |
| PDF evidence unit | Page-based evidence | Overlapping text chunks |
| Platform linking | Shared function | Shared function |
| Criterion linking | Explicit linking | No separate criterion linking |
| Aggregation | Complete score retrieval and deterministic counting | Top-5 similarity retrieval |
| Answer generation | Shared Qwen generator | Shared Qwen generator |

These differences represent the implemented retrieval architectures rather than identical retrieval capabilities.

GraphRAG's dedicated aggregation logic provides access to complete structured populations, whereas Vector RAG retrieves a limited number of relevant records.

GraphRAG and Vector RAG construction times also have different measurement conditions: the recorded graph run reused an existing graph, while the vector run populated an empty collection. The build times therefore do not establish a controlled fresh-construction speed comparison.

## 8. Reusable Implementation & Outputs

### Vector-Specific Python Modules

| Module | Purpose |
| --- | --- |
| [`vector_retriever.py`](clauselens/vector_retriever.py) | Corpus construction, embedding, indexing, retrieval, index verification, export, and reuse |
| [`vector_experiments.py`](clauselens/vector_experiments.py) | Optional Qdrant and hybrid retrieval experiments |

The common Python modules remain documented in Task 3 and are not duplicated here.

### Exported Results

| Output | Purpose |
| --- | --- |
| [task4_index_manifest.json](results/task4_index_manifest.json) | Records index configuration, corpus size, dataset fingerprints, and build metadata. |
| [vector_build_timings.csv](results/vector_build_timings.csv) | Records measured corpus preparation, embedding, insertion, verification, and total construction times. |
| [task4_development.json](results/task4_development.json) | Stores the development question, retrieved evidence, generated answer, citations, and execution measurements. |
| [task4_code_manifest.json](results/task4_code_manifest.json) | Records SHA-256 fingerprints of the exported vector modules and reused Task 3 modules. |
| `Task4_ChromaDB_Index.zip` | Contains the persistent vector database, complete corpus, and index manifest required for later evaluation. |

The saved index can be reopened using `open_saved_index()`, which verifies dataset identity, corpus fingerprints, embedding configuration, ChromaDB version, and stored evidence consistency.

Subsequent benchmark evaluation reuses this index rather than rebuilding the embeddings.

---

**Outcome:** Task 4 establishes a persistent Vector RAG baseline containing 14,191 searchable evidence records. It combines metadata-filtered semantic retrieval with the shared generation framework, providing a reproducible basis for comparison against GraphRAG.
