# Task 3 — GraphRAG Implementation

## 1. Objective

Implement a GraphRAG pipeline that retrieves relevant evidence from the Neo4j knowledge graph and generates source-grounded answers about historical Terms of Service (ToS).

The system combines graph traversal, full-text search, semantic ranking, structured aggregation, and LLM-based answer generation.

## 2. Inputs & Graph Readiness

| Input | Purpose |
| --- | --- |
| Task 1 canonical evidence | Provides platform metadata, evaluation scores, criterion definitions, and evidence identifiers. |
| Task 2 Neo4j graph | Provides connected entities, structured facts, document provenance, and indexed textual evidence. |

Before retrieval, the pipeline verifies the existing graph through a read-only Neo4j connection.

- All seven node labels verified.
- All 2,400 platform–criterion score records matched against canonical source values.
- Both PDF and annotation full-text indexes confirmed online.
- Existing graph reused without modification.

## 3. GraphRAG Pipeline

```mermaid
flowchart TD
    A["User Question"] --> B["Entity Linking"]
    B --> C{"Query Routing"}

    C -->|Aggregation| D["Score Census"]
    C -->|Definition| E["Codebook Lookup"]
    C -->|General| F["Graph and Text Search"]

    D --> G["Calculate Counts"]
    F --> H["Semantic Ranking"]

    G --> I["Top-5 Evidence"]
    E --> I
    H --> I

    I --> J["Context Preparation"]
    J --> K["Qwen3 LLM"]
    K --> L["Response Validation"]
    L --> M["Answer or Refusal"]
```

### Stage 1 — Entity Linking

Identify relevant platforms and evaluation criteria from the question.

- Platform names are detected using longest-name-first matching.
- Criteria are identified through exact name and code matching, combined with semantic similarity.
- Multiple question clauses are examined to identify relevant criteria.

| Configuration | Value |
| --- | --- |
| Embedding model | `intfloat/multilingual-e5-small` |
| Embedding dimensions | 384 |
| Minimum semantic similarity | 0.76 |
| Similarity margin | 0.035 |
| Maximum linked criteria | 3 |

**Key functions:** `link_platforms()`, `linked_question()`

**Purpose:** Connect natural-language questions to relevant graph entities.

### Stage 2 — Question Routing

Select the retrieval strategy based on the question and identified entities.

| Retrieval Route | Operation |
| --- | --- |
| Aggregation | Retrieve complete relevant score records and calculate counts. |
| Definition | Retrieve criterion-specific score meanings. |
| General evidence | Retrieve structured facts, reviewer annotations, and original PDF passages. |

**Key function:** `graph_adapter()`

**Purpose:** Use an appropriate retrieval strategy instead of treating every question as a text similarity search.

### Stage 3 — Graph Retrieval

Execute predefined, parameterised Cypher queries to retrieve connected evidence.

| Graph Path | Retrieved Information |
| --- | --- |
| Platform → Criterion → Score Meaning | Recorded scores and their meanings |
| Platform → Document → PDF Page | Original contractual text |
| Platform → Annotation → Criterion | Criterion-related reviewer comments |
| Annotated Document → Annotation | Original DOCX source information |
| Annotation → Matched PDF Page | Exact page reference, when available |

#### Core Cypher Templates

| Template | Purpose |
| --- | --- |
| `Q_SCORE` | Retrieve recorded scores and meanings. |
| `Q_CRITERION_ANNOTATIONS` | Retrieve criterion-related reviewer evidence. |
| `Q_DEFINITIONS` | Retrieve criterion definitions. |
| `Q_FULLTEXT_PAGES` | Search original PDF text. |
| `Q_FULLTEXT_ANNOTATIONS` | Search reviewer comments and text anchors. |
| `AGG_ROWS` | Retrieve complete relevant score records. |

Annotations without an exact PDF page match retain their original DOCX provenance.

**Purpose:** Retrieve relevant evidence while preserving relationships, source identity, and available provenance.

### Stage 4 — Deterministic Aggregation

For aggregation questions, Cypher retrieves the complete relevant population of score records. Python then calculates:

- Counts grouped by evaluation score.
- Counts filtered by platform language or sector.
- Joint counts involving two evaluation criteria.
- Counts satisfying both or either condition using set intersection and union.

Missing scores remain distinguishable from recorded scores.

**Key functions:** `aggregate_scope()`, `aggregate_graph()`

**Purpose:** Calculate population-level results from complete structured records rather than estimating counts from retrieved text samples.

### Stage 5 — Evidence Ranking & Selection

Candidate graph facts, reviewer annotations, and PDF passages are ranked using multilingual E5 semantic similarity.

Duplicate evidence is removed using source identifiers, and a maximum of five evidence items is selected.

Aggregation summaries and criterion definitions retain their constructed ordering instead of undergoing ordinary semantic ranking.

**Key functions:** `embed_passages()`, `embed_query()`, `unique_items()`

**Purpose:** Prioritise relevant evidence and reduce redundant context.

### Stage 6 — Context Preparation

Selected evidence is formatted into numbered entries such as `[E1]` and `[E2]`, while retaining the corresponding source identifiers.

| Configuration | Value |
| --- | --- |
| Maximum evidence items | 5 |
| Maximum platforms processed | 3 |
| Maximum PDF excerpt | 900 characters |
| Ordinary evidence item limit | 1,800 characters |
| Combined prompt and generation budget | 4,096 tokens |
| Maximum generated tokens | 384 |

Aggregation summaries are exempt from ordinary character truncation but remain subject to the overall token budget.

**Key functions:** `keyword_window()`, `render_common()`, `fit_shared()`

**Purpose:** Provide relevant, traceable evidence within the model's context budget.

### Stage 7 — Answer Generation

| Configuration | Value |
| --- | --- |
| Development model | `Qwen/Qwen3-4B-Instruct-2507` |
| Precision | FP16 |
| Decoding | Greedy |
| Random seed | 506 |
| Execution device | NVIDIA Tesla T4 |

The LLM is instructed to answer using only the supplied historical evidence, cite factual claims, distinguish reviewer observations from legal conclusions, and refuse unsupported questions.

**Key functions:** `load_model()`, `user_prompt()`, `generate_from_row()`

**Purpose:** Generate source-grounded answers using a reusable generation framework.

### Stage 8 — Response Validation

Generated responses follow a structured JSON format.

| Field | Meaning |
| --- | --- |
| `answer` | Generated answer |
| `citations` | Referenced evidence identifiers |
| `refused` | Whether the model declined to answer |

The pipeline checks JSON structure, citation-ID availability, citation consistency, and whether refused responses contain citations.

**Key functions:** `parse_generation()`, `citation_validation()`

**Purpose:** Produce structured and traceable responses suitable for systematic evaluation.

Citation-ID validity does not guarantee factual correctness or evidence faithfulness.

## 4. Development Testing & Outcomes

Three development questions were executed to examine the core pipeline capabilities.

### Test 1 — Relationship-Based Retrieval

**Question:** Which reviewer-marked Spotify clauses mention arbitration and what source documents contain them?

**Outcome:** The generated answer identified arbitration-related clauses and cited evidence from:

- `Annotated ToS/Annotator 2/Spotify.docx`
- `Annotated ToS/Annotator 1/Spotify.docx`

This demonstrates retrieval of reviewer evidence with original document provenance.

### Test 2 — Cross-Platform Aggregation

**Question:** How many platforms have `ltd = -1` in the original study?

| Measure | Result |
| --- | ---: |
| Verified structured count | 72 |
| Generated answer | 47 |
| Citation-ID validation | Passed |
| Answer correctness | Incorrect |

The generated answer failed to reproduce the verified count.

This demonstrates why structured retrieval, citation validity, and answer correctness must be evaluated separately.

### Test 3 — Insufficient Evidence

**Question:** What does Spotify's current 2026 Terms of Service say?

**Generated answer:**

> I cannot answer this reliably from the historical Terms of Service evidence available in this dataset.

The model appropriately refused to answer a question outside the historical dataset's scope.

### Development Summary

| Capability | Outcome |
| --- | --- |
| Neo4j graph access | Verified |
| Relationship-based retrieval | Demonstrated |
| Source-cited generation | Demonstrated |
| Aggregation answer generation | Incorrect count observed |
| Insufficient-evidence refusal | Demonstrated |
| Citation-ID validation | Passed for all three questions |
| Response parser tests | Passed |

These development tests establish functional readiness, not overall GraphRAG accuracy.

## 5. Reusable Python Package

| Module | Responsibility |
| --- | --- |
| [`config.py`](clauselens/config.py) | Shared configuration |
| [`environment.py`](clauselens/environment.py) | Dependency and environment setup |
| [`data.py`](clauselens/data.py) | Data loading and platform linking |
| [`embedding.py`](clauselens/embedding.py) | Semantic embeddings |
| [`graph_retriever.py`](clauselens/graph_retriever.py) | Graph retrieval, routing, aggregation, and ranking |
| [`generator.py`](clauselens/generator.py) | Context preparation, generation, and response validation |
| [`__init__.py`](clauselens/__init__.py) | Package initialisation and version |

The modular implementation separates retrieval from generation, allowing common components to be reused by Vector RAG and the comparative evaluation pipeline.

## 6. Exported Results

| Output File | Purpose |
| --- | --- |
| [task3_development.json](results/task3_development.json) | Stores the three development questions, retrieved evidence, generated answers, citations, and execution measurements. |
| [graph_counts.json](results/graph_counts.json) | Records verified graph node counts, supporting graph coverage verification. |
| [task3_code_manifest.json](results/task3_code_manifest.json) | Records the package version and SHA-256 file fingerprints to verify the exported code version. |

The executed notebook contains the complete implementation. The exported Python package supports reuse, while the JSON files preserve development results and reproducibility records.

---

**Outcome:** Task 3 establishes a reusable GraphRAG pipeline combining graph-based evidence retrieval, semantic ranking, deterministic aggregation, and grounded generation. Development testing demonstrates its core functionality and identifies answer-generation limitations for subsequent benchmark evaluation.
