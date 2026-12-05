# Task 3 — GraphRAG Implementation

## 1. Objective

Implement a Graph-based Retrieval-Augmented Generation (GraphRAG) pipeline that retrieves relevant evidence from the Neo4j knowledge graph and generates source-grounded answers about historical Terms of Service (ToS).

The pipeline combines structured graph traversal, full-text search, semantic ranking, deterministic aggregation, and LLM-based answer generation.

## 2. Inputs & Graph Readiness

| Input | Purpose |
| --- | --- |
| Task 1 canonical evidence | Platform metadata, textual evidence, evaluation scores, criterion definitions, and source identifiers. |
| Task 2 Neo4j knowledge graph | Structured relationships, evidence provenance, graph traversal, and indexed text search. |

## 3. End-to-End GraphRAG Pipeline

```mermaid
flowchart TD
    A[User Question] --> B[Platform and Criterion Linking]
    B --> C{Question Routing}

    C -->|Aggregation| D[Retrieve Complete Score Records]
    D --> E[Calculate Counts and Set Operations]

    C -->|Definition| F[Retrieve Criterion Definitions]

    C -->|General Evidence| G[Graph Traversal and Full-text Search]
    G --> H[Semantic Evidence Ranking]

    E --> I[Deduplication and Top-5 Evidence Selection]
    F --> I
    H --> I

    I --> J[Context Formatting and Token Budget]
    J --> K[Qwen3 Answer Generation]
    K --> L[JSON Parsing and Citation Validation]
    L --> M[Final Answer or Refusal]
```

### Stage 1 — Platform and Criterion Linking

The pipeline identifies which platforms and evaluation criteria are relevant to the question.

- Platform names are identified through case-insensitive, longest-name-first matching.
- Evaluation criteria are identified through exact name and code matching, combined with semantic similarity.
- Questions containing multiple conditions are also examined at clause level.

| Configuration | Value |
| --- | --- |
| Embedding model | `intfloat/multilingual-e5-small` |
| Embedding dimensions | 384 |
| Minimum criterion similarity | 0.76 |
| Similarity margin from the highest-scoring candidate | 0.035 |
| Maximum linked criteria | 3 |

**Key functions:** `link_platforms()`, `linked_question()`

**Purpose:** Connect natural-language questions to relevant graph entities and reduce irrelevant retrieval.

### Stage 2 — Question Routing

The pipeline determines which retrieval strategy is appropriate for the question.

| Question Type | Retrieval Strategy |
| --- | --- |
| Platform-specific questions | Retrieve recorded scores, reviewer annotations, and original PDF evidence. |
| Criterion definition questions | Retrieve source-defined score meanings directly from the graph. |
| Aggregation questions | Retrieve complete relevant score records and calculate population-level results. |
| General textual questions | Retrieve relevant passages through graph-connected full-text search. |

**Key function:** `graph_adapter()`

**Purpose:** Apply an appropriate retrieval method rather than treating every question as a simple text similarity search.

### Stage 3 — Graph-Based Evidence Retrieval

The pipeline executes predefined, parameterised Cypher queries against Neo4j.

| Graph Traversal | Retrieved Information |
| --- | --- |
| Platform → Criterion → Score Meaning | Recorded evaluation scores and their meanings |
| Platform → Document → PDF Page | Original contractual text and page-level evidence |
| Platform → Annotation → Criterion | Reviewer comments associated with evaluation criteria |
| Annotated Document → Annotation | Original reviewer document provenance |
| Annotation → Matched PDF Page | Exact PDF page location, when available |

Neo4j full-text indexes are also used to retrieve relevant PDF passages and reviewer annotations.

#### Important Cypher Templates

| Template | Responsibility |
| --- | --- |
| `Q_SCORE` | Retrieve recorded scores and corresponding meanings. |
| `Q_CRITERION_ANNOTATIONS` | Retrieve criterion-related reviewer evidence. |
| `Q_DEFINITIONS` | Retrieve criterion-specific score definitions. |
| `Q_FULLTEXT_PAGES` | Search indexed original PDF text. |
| `Q_FULLTEXT_ANNOTATIONS` | Search indexed reviewer annotations. |
| `AGG_ROWS` | Retrieve complete score records for aggregation. |

Annotations without an established PDF page match retain their original DOCX source information.

**Purpose:** Retrieve evidence with explicit relationships and source provenance instead of relying exclusively on isolated text passages.

### Stage 4 — Deterministic Aggregation

For aggregation questions, the pipeline retrieves the complete relevant population of platform–criterion score records.

Python then calculates:

- Counts grouped by recorded evaluation score.
- Language-specific and sector-specific counts.
- Joint conditions involving two evaluation criteria.
- Platform counts satisfying both conditions using set intersection.
- Unique platform counts satisfying either condition using set union.

Missing evaluation scores are preserved separately from recorded scores.

The calculated summaries include population sizes, score meanings, counts, and supporting source identifiers.

**Key functions:** `aggregate_scope()`, `aggregate_graph()`

**Purpose:** Calculate population-level results from complete structured records rather than asking the LLM to estimate counts from a limited evidence sample.

### Stage 5 — Evidence Ranking and Selection

For ordinary evidence-retrieval questions, candidate graph facts, annotations, and PDF passages are ranked using multilingual E5 semantic similarity.

The pipeline then removes duplicate evidence items and retains a maximum of five items.

Aggregation summaries and criterion definitions retain their constructed ordering rather than undergoing ordinary semantic ranking.

**Key functions:** `embed_passages()`, `embed_query()`, `keyword_window()`, `unique_items()`

**Purpose:** Prioritise relevant evidence while reducing redundant or unrelated information supplied to the LLM.

### Stage 6 — Context Preparation

Selected evidence is formatted into numbered entries such as `[E1]`, `[E2]`, and `[E3]`.

Each evidence item retains its corresponding source identifiers.

| Configuration | Value |
| --- | --- |
| Maximum retrieved evidence items | 5 |
| Maximum platforms processed per platform-specific retrieval | 3 |
| Maximum PDF text window | 900 characters |
| Maximum characters per ordinary evidence item | 1,800 |
| Combined prompt and generation budget | 4,096 tokens |
| Maximum generated tokens | 384 |

Aggregation summaries are exempt from ordinary character truncation but remain subject to the overall token budget.

Lower-priority evidence items are removed when necessary to satisfy the token limit.

**Key functions:** `render_common()`, `fit_shared()`

**Purpose:** Provide a controlled, traceable context containing relevant evidence within the model's token budget.

### Stage 7 — Grounded Answer Generation

The retrieved evidence and question are passed to the development LLM.

| Configuration | Value |
| --- | --- |
| Model | `Qwen/Qwen3-4B-Instruct-2507` |
| Precision | FP16 |
| Decoding | Greedy |
| Maximum generated tokens | 384 |
| Random seed | 506 |
| Execution device | NVIDIA Tesla T4 |

The generation prompt instructs the model to use only the supplied historical evidence, cite factual claims, distinguish reviewer observations from verified legal conclusions, and refuse unsupported questions.

**Key functions:** `load_model()`, `user_prompt()`, `generate_from_row()`

**Purpose:** Generate evidence-grounded answers using a consistent generation framework that can also be reused by Vector RAG.

### Stage 8 — Response Parsing and Citation Validation

The generated response follows a structured JSON format.

| Response Field | Description |
| --- | --- |
| `answer` | Generated answer with evidence references |
| `citations` | Evidence identifiers cited in the answer |
| `refused` | Whether the model declined to answer |

The pipeline checks whether:

- The response follows the expected JSON structure.
- Cited evidence identifiers exist in the supplied context.
- Citations in the answer match the citation list.
- Refused answers contain no citations.

**Key functions:** `parse_generation()`, `citation_validation()`

**Purpose:** Produce structured, traceable responses suitable for subsequent automated evaluation.

Citation-ID validity does not independently establish answer correctness or evidence faithfulness.

## 4. Development Testing & Outcomes

Three development questions were executed to examine the pipeline's core capabilities.

### Test 1 — Relationship-Based Evidence Retrieval

**Question:** Which reviewer-marked Spotify clauses mention arbitration and what source documents contain them?

**Observed outcome:** The generated answer identified reviewer-marked arbitration clauses and cited evidence associated with both reviewer documents:

- `Annotated ToS/Annotator 2/Spotify.docx`
- `Annotated ToS/Annotator 1/Spotify.docx`

**Demonstrated capability:** Retrieval of reviewer evidence together with original document provenance.

### Test 2 — Cross-Platform Aggregation

**Question:** How many platforms have `ltd = -1` in the original study?

| Measure | Result |
| --- | ---: |
| Verified structured count from Task 2 | 72 |
| Generated answer | 47 |
| Citation-ID validation | Passed |
| Answer correctness | Incorrect |

The generated answer did not reproduce the verified structured count.

**Key finding:** Structured retrieval and valid citation identifiers do not guarantee correct numerical answer generation. Retrieval quality and answer correctness must therefore be evaluated separately.

### Test 3 — Insufficient Evidence Handling

**Question:** What does Spotify's current 2026 Terms of Service say?

**Generated answer:**

> I cannot answer this reliably from the historical Terms of Service evidence available in this dataset.

**Demonstrated capability:** Appropriate refusal when the requested information falls outside the historical evidence.

### Development Summary

| Capability | Outcome |
| --- | --- |
| Neo4j connectivity | Verified |
| Relationship-based retrieval | Demonstrated |
| Source-cited answer generation | Demonstrated |
| Numerical answer generation | Aggregation error observed |
| Insufficient-evidence refusal | Demonstrated |
| Citation-ID validation | Passed for all three questions |
| Structured response parser tests | Passed |

These are development tests, not formal benchmark results.

The complete retrieved evidence, generated responses, citations, and execution measurements are available in [task3_development.json](results/task3_development.json).

## 5. Reusable Python Implementation

The implementation is organised into a reusable Python package.

| Module | Responsibility |
| --- | --- |
| [`config.py`](clauselens/config.py) | Shared model, retrieval, and generation settings |
| [`environment.py`](clauselens/environment.py) | Dependencies, execution environment, and random seeds |
| [`data.py`](clauselens/data.py) | Canonical data loading, evidence preparation, and platform linking |
| [`embedding.py`](clauselens/embedding.py) | Multilingual embedding and semantic similarity |
| [`graph_retriever.py`](clauselens/graph_retriever.py) | Graph connectivity, criterion linking, retrieval routing, Cypher queries, aggregation, and evidence ranking |
| [`generator.py`](clauselens/generator.py) | Context preparation, answer generation, JSON parsing, and citation validation |
| [`__init__.py`](clauselens/__init__.py) | Package initialisation and version information |

The separation between retrieval and generation allows GraphRAG and Vector RAG to share common generation components during comparative evaluation.

---

**Outcome:** Task 3 establishes a functional, reusable GraphRAG pipeline that combines structured graph retrieval, semantic evidence ranking, deterministic aggregation, and grounded answer generation. Development testing demonstrates its core capabilities and identifies limitations that require systematic evaluation in subsequent tasks.
