# Task 2 — Graph Model Design & Neo4j Implementation

## 1. Objective

Construct a source-grounded property graph that connects online platforms, historical Terms of Service (ToS) documents, reviewer annotations, evaluation criteria, and recorded scores.

Task 2 transforms the data prepared in Task 1 into a structured knowledge graph that serves as the retrieval foundation for Task 3.

**Task 1 — Data Preparation → Task 2 — Knowledge Graph → Task 3 — GraphRAG**

## 2. Task 1 Inputs & Design Decisions

Task 2 uses 11 exported files from Task 1, together with the original ToS dataset for independent source validation.

| Task 1 Input | Purpose in Task 2 |
| --- | --- |
| `canonical_platform_master.csv` | Create platform nodes using standardised metadata and platform IDs. |
| `platform_source_mapping.csv` | Associate platforms with their original PDFs and annotated DOCX files. |
| `canonical_pdf_page_index.csv` and `pdf_page_evidence.jsonl` | Create page-level evidence nodes containing original document text. |
| `canonical_annotation_index.csv` and `annotated_comment_evidence.jsonl` | Create annotation nodes containing reviewer comments and associated text passages. |
| `platform_criterion_scores.csv` | Connect platforms to evaluation criteria while preserving recorded and missing scores. |
| `evaluation_codebook.csv` | Represent criterion-specific score meanings. |
| `comment_tag_candidates.csv` | Identify candidate connections between reviewer annotations and evaluation criteria. |
| `REVIEW_filename_aliases.csv` | Validate uncertain platform-to-document mappings. |
| `REVIEW_annotation_spotcheck.csv` | Compare extracted annotations against the original DOCX documents. |

### EDA-Driven Design Decisions

| Task 1 Discovery | Graph Design Decision |
| --- | --- |
| Multiple evidence sources exist for each platform. | Separate platforms, PDFs, pages, annotated documents, and reviewer annotations into distinct node types. |
| Evaluation scores have criterion-specific meanings. | Create separate criterion and score-definition nodes. |
| 255 evaluation scores are missing. | Preserve all 2,400 platform–criterion combinations without replacing missing scores with zero. |
| Reviewer comments refer to original text passages. | Preserve both comments and their associated passages within annotation nodes. |
| Extracted text anchors may not match PDF pages exactly. | Create page-level relationships only when a unique text match is established. |
| Reviewer comments contain potential criterion references. | Connect annotations to criteria only when source-defined codes are explicitly observed. |

## 3. Source Validation & Evidence Preparation

Before graph construction, the Task 1 outputs were checked against the original source documents.

### Source Reconciliation

| Data Component | Task 1 | Task 2 |
| --- | ---: | ---: |
| Online platforms | 100 | 100 |
| Original PDF documents | 101 | 100 |
| PDF pages | 1,602 | 1,590 |
| Annotated DOCX files | 199 | 199 |
| Reviewer comments | 5,887 | 5,887 |
| Evaluation score positions | 2,400 | 2,400 |

The unassigned `PayU.pdf` and its 12 pages were excluded because they could not be associated with a platform record. All 5,887 reviewer comments were retained.

### Independent Source Checks

- All seven candidate filename aliases were supported by automated checks against the original source files and associated textual evidence.
- All 20 sampled reviewer annotations passed technical extraction checks against the original DOCX XML, including comment identity, comment text, and associated text passages.
- SHA-256 fingerprints were recorded for all 11 Task 1 input files to support reproducibility.

These checks establish technical source consistency, not independent legal correctness.

### Annotation-to-PDF Alignment

A reviewer annotation contains a comment and the original passage being discussed. To establish page-level provenance, the associated passage was compared against the pages of the corresponding platform's PDF.

The matching procedure:

1. Normalise annotation and PDF text to accommodate formatting differences.
2. Require at least 70 normalised characters and 10 words.
3. Search only within the corresponding platform's PDF pages.
4. Create a relationship only when the complete normalised passage occurs on exactly one page.

| Matching Outcome | Annotations | Interpretation |
| --- | ---: | --- |
| Unique exact match | 3,385 | The passage was located on exactly one PDF page. |
| Insufficient text length | 1,587 | The passage did not satisfy the minimum length requirements. |
| No exact match | 754 | The complete passage was not found on a PDF page. |
| Ambiguous match | 161 | The passage appeared on multiple pages. |
| **Total** | **5,887** | All extracted reviewer comments were assessed. |

Only the 3,385 uniquely matched annotations received an `EXACT_TEXT_IN_PAGE` relationship. The remaining annotations were retained without an unsupported PDF page connection.

### Reviewer-to-Criterion Connections

Reviewer comments were examined for literal references to the evaluation codes defined in the source codebook.

The process recovered 659 additional compact criterion-tag occurrences and excluded 2,277 unresolved shorthand or other tag candidates.

A total of 3,143 `REPORTS_CRITERION_CODE` relationships were constructed.

These relationships record criterion codes explicitly mentioned by reviewers. They do not establish independently verified legal interpretations or agreement with the final structured evaluation scores.

## 4. Property Graph Schema

The graph uses seven node labels and nine directed relationship types.

![ClauseLens Property Graph Schema](figures/graph_schema.png)

### Node Design

Every node has a deterministic, unique `id` property.

| Node Label | Main Properties | Purpose |
| --- | --- | --- |
| `CLPlatform` | `platform_id`, `name`, `language`, `sector`, `historical_date`, `source` | Central entity representing an online platform. |
| `CLDocument` | `source_file`, `platform_id`, `kind` | Original platform ToS PDF. |
| `CLPage` | `page`, `text`, `platform_id`, `source_file` | Page-level original textual evidence. |
| `CLAnnotatedSource` | `source_file`, `platform_id`, `reviewer`, `kind` | Original annotated DOCX document. |
| `CLAnnotation` | `platform_id`, `reviewer`, `comment_text`, `anchor_text`, `source_file`, `source_comment_id`, `anchor_complete`, `legal_interpretation_verified` | Individual reviewer comment and its associated text passage. |
| `CLCriterion` | `code`, `source` | Evaluation criterion defined by the dataset. |
| `CLScoreMeaning` | `criterion_code`, `score`, `meaning`, `general_category` | Source-defined interpretation of a particular criterion score. |

### Relationship Design

Relationship direction describes how one graph entity connects to another.

| Source → Target | Relationship | Cardinality |
| --- | --- | --- |
| Platform → Document | `HAS_TOS_DOCUMENT` | One-to-one |
| Document → Page | `HAS_PAGE` | One-to-many |
| Platform → AnnotatedSource | `HAS_ANNOTATED_SOURCE` | One-to-zero-or-two |
| AnnotatedSource → Annotation | `CONTAINS_ANNOTATION` | One-to-many |
| Platform → Annotation | `HAS_ANNOTATION` | One-to-many |
| Platform → Criterion | `HAS_RECORDED_SCORE` | 24 criterion connections per platform |
| Criterion → ScoreMeaning | `HAS_DEFINED_VALUE` | One-to-three |
| Annotation → Page | `EXACT_TEXT_IN_PAGE` | Zero or one page per annotation |
| Annotation → Criterion | `REPORTS_CRITERION_CODE` | Many-to-many, optional |

### Relationship Properties

Relationships also store contextual information about their connections.

| Relationship | Key Properties |
| --- | --- |
| `HAS_TOS_DOCUMENT` | `approved_mapping` |
| `HAS_PAGE` | `page`, `source_evidence_id` |
| `HAS_ANNOTATED_SOURCE` | `reviewer`, `source_file` |
| `CONTAINS_ANNOTATION` | `source_comment_id`, `evidence_id` |
| `HAS_ANNOTATION` | `reviewer`, `evidence_id` |
| `HAS_RECORDED_SCORE` | `value`, `value_available`, `source`, `platform_id` |
| `HAS_DEFINED_VALUE` | `source` |
| `EXACT_TEXT_IN_PAGE` | `method`, `legal_meaning_verified` |
| `REPORTS_CRITERION_CODE` | `source_file`, `source_comment_id`, `reviewer`, `observed_tag_tokens`, `reported_score_tokens`, `occurrence_count`, `mapping_method`, `legal_interpretation_verified`, `claim_type` |

### Important Design Choices

- **Score relationships:** All 2,400 platform–criterion connections are preserved, including 255 missing scores. Missing scores have `value_available = false` rather than an artificial score of zero.
- **Score definitions:** Each of the 24 criteria has three source-defined score meanings, producing 72 `CLScoreMeaning` nodes.
- **Evidence provenance:** Original PDFs, PDF pages, annotated documents, and reviewer annotations remain distinguishable.
- **Direct annotation access:** `HAS_ANNOTATION` provides direct platform-to-comment retrieval, while `CONTAINS_ANNOTATION` preserves the original DOCX source.
- **Conservative evidence linking:** Optional page and criterion relationships prevent unsupported evidence associations.

The complete schema definitions are available in `results/node_schema.csv` and `results/relationship_schema.csv`.

## 5. Graph Construction in Neo4j Aura

The prepared evidence was transformed into node and relationship records before importing it into Neo4j Aura.

### Construction Workflow

| Stage | Operation |
| --- | --- |
| 1. Source preparation | Load Task 1 evidence and validate original document mappings. |
| 2. Schema definition | Define node labels, properties, relationship types, and directions. |
| 3. Node staging | Generate deterministic identifiers and populate node properties. |
| 4. Relationship staging | Construct typed relationships and verify their endpoints. |
| 5. Database preparation | Create or reuse uniqueness constraints and retrieval indexes. |
| 6. Batch ingestion | Import nodes and relationships using Cypher `UNWIND` and `MERGE`. |
| 7. Database verification | Compare imported counts, node identities, and relationship endpoints against the staged graph. |

### Constraints & Indexes

| Database Structure | Count | Purpose |
| --- | ---: | --- |
| Uniqueness constraints | 7 | Ensure unique node IDs within each node label. |
| Full-text indexes | 2 | Support text search over PDF pages and reviewer annotation text. |
| Platform name index | 1 | Support platform name lookup. |

### Batched Ingestion

`UNWIND` processes multiple input records within a query, while `MERGE` matches an existing graph entity or creates it when absent.

The node import matches records using their unique IDs. Relationship import matches existing source and target nodes using their labels and IDs, then merges relationships using deterministic edge identifiers.

This supports repeatable graph ingestion without unnecessarily duplicating graph entities or resetting the database.

## 6. Graph Construction Results

The completed ClauseLens graph contains **7,972 nodes and 22,663 directed relationships**, verified against Neo4j Aura during the recorded notebook execution.

### Node Counts

| Node Label | Count |
| --- | ---: |
| `CLPlatform` | 100 |
| `CLDocument` | 100 |
| `CLPage` | 1,590 |
| `CLAnnotatedSource` | 199 |
| `CLAnnotation` | 5,887 |
| `CLCriterion` | 24 |
| `CLScoreMeaning` | 72 |
| **Total** | **7,972** |

![Neo4j Node Counts](figures/neo4j_node_counts.png)

### Relationship Counts

| Relationship Type | Count |
| --- | ---: |
| `HAS_TOS_DOCUMENT` | 100 |
| `HAS_PAGE` | 1,590 |
| `HAS_ANNOTATED_SOURCE` | 199 |
| `CONTAINS_ANNOTATION` | 5,887 |
| `HAS_ANNOTATION` | 5,887 |
| `HAS_RECORDED_SCORE` | 2,400 |
| `HAS_DEFINED_VALUE` | 72 |
| `EXACT_TEXT_IN_PAGE` | 3,385 |
| `REPORTS_CRITERION_CODE` | 3,143 |
| **Total** | **22,663** |

### Graph Construction Cost

The notebook records separate timings for source preparation, graph staging, index setup, node ingestion, relationship ingestion, and final index readiness.

The recorded Aura execution was a MERGE/check run with an existing graph and indexes. Therefore, its measured cost must not be interpreted as fresh database construction time.

Detailed measurements are available in `results/graph_build_timings.csv`.

## 7. Graph Testing & Structural Audit

The graph was tested before and after database ingestion.

| Test | Observed Result |
| --- | --- |
| Unique platform IDs | 100 distinct platforms |
| Platform–criterion combinations | 2,400 unique score positions |
| Source and technical quality gates | 9/9 passed |
| Staged relationship endpoint integrity | Passed; no missing endpoints |
| Staged graph versus Aura node counts | Exact match |
| Staged graph versus Aura relationship counts | Exact match |
| Staged versus Aura node identities | Exact match |
| Relationship IDs, directions, and typed endpoints | Exact match |
| Exploratory Cypher queries | Five successfully executed |

### Graph Connectivity

| Structural Measure | Result |
| --- | ---: |
| Connected components with all graph relationships | 1 |
| Nodes in the largest connected component | 7,972 |
| Isolated nodes | 0 |
| Components after removing score and definition connections | 77 |
| Components after removing all criterion-related hubs | 196 |

Connectivity was analysed using an undirected representation of the staged graph.

The audit shows that shared criteria contribute substantially to graph connectivity. A fully connected graph does not, by itself, establish cross-platform reasoning accuracy or GraphRAG effectiveness.

## 8. Exploratory Cypher Queries

Five queries were executed against Neo4j Aura to verify that the constructed graph supports the intended retrieval operations.

### Query 1 — Retrieve Platform Evaluation Scores

**Purpose:** Retrieve the recorded evaluation scores for Baidu AI Cloud (`platform_id = 1`).

```cypher
MATCH (p:CLPlatform)-[s:HAS_RECORDED_SCORE]->(c:CLCriterion)
WHERE p.platform_id = 1
RETURN p.name AS platform,
       c.code AS criterion,
       s.value AS recorded_score
ORDER BY criterion
LIMIT 25
```

Selected observed results:

| Platform | Criterion | Recorded Score |
| --- | --- | ---: |
| Baidu AI Cloud | IP | -1 |
| Baidu AI Cloud | acc_del | -1 |
| Baidu AI Cloud | arb | 1 |
| Baidu AI Cloud | class | 1 |
| Baidu AI Cloud | cnt_retr | 1 |

**Verification:** Platform-specific evaluation scores can be retrieved through structured relationships without searching the original document text.

### Query 2 — Retrieve the Meaning of an Evaluation Score

**Purpose:** Retrieve Baidu AI Cloud's recorded `ltd` (limitation of liability) score and its source-defined meaning.

```cypher
MATCH (p:CLPlatform)-[s:HAS_RECORDED_SCORE]->(c:CLCriterion)
      -[:HAS_DEFINED_VALUE]->(m:CLScoreMeaning)
WHERE p.platform_id = 1
  AND c.code = 'ltd'
  AND s.value = m.score
RETURN p.name AS platform,
       c.code AS criterion,
       s.value AS recorded_score,
       m.meaning AS source_defined_meaning
LIMIT 5
```

**Observed result:** Baidu AI Cloud has a recorded `ltd` score of −1. The corresponding codebook definition concerns unlawful limitation of liability for damages.

![Score Meaning Graph](figures/neo4j_score_meaning.png)

**Verification:** The graph connects a platform's recorded score to its criterion-specific definition rather than interpreting the numerical value independently.

### Query 3 — Aggregate Scores Across Platforms

**Purpose:** Count platforms belonging to each recorded score category for the `ltd` criterion.

```cypher
MATCH (p:CLPlatform)-[s:HAS_RECORDED_SCORE]->(c:CLCriterion)
WHERE c.code = 'ltd'
  AND s.value IS NOT NULL
RETURN c.code AS criterion,
       s.value AS score,
       count(p) AS platforms
ORDER BY score
```

Observed results:

| Criterion | Recorded Score | Platform Count |
| --- | ---: | ---: |
| ltd | -1 | 72 |
| ltd | 0 | 15 |
| ltd | 1 | 13 |
| **Total** | | **100** |

![Neo4j Aggregation Result](figures/neo4j_aggregation.png)

**Verification:** The graph supports exact cross-platform aggregation using recorded structured scores.

### Query 4 — Retrieve Original Document Evidence

**Purpose:** Retrieve the original ToS document and page-level text for Baidu AI Cloud.

```cypher
MATCH (p:CLPlatform)-[:HAS_TOS_DOCUMENT]->(d:CLDocument)
      -[:HAS_PAGE]->(pg:CLPage)
WHERE p.platform_id = 1
RETURN p.name AS platform,
       d.source_file AS source,
       pg.page AS page,
       substring(pg.text, 0, 200) AS excerpt
ORDER BY page
LIMIT 5
```

**Observed result:** The query retrieved the first five pages of `Clear ToS/Baidu AI Cloud.pdf`, together with their extracted text excerpts.

![Platform Document and Page Relationships](figures/neo4j_document_graph.png)

*The visualization shows a smaller sample of the document-to-page relationships.*

**Verification:** Original textual evidence remains traceable to its platform, source document, and page number.

### Query 5 — Retrieve Reviewer-Reported Criteria and Supporting Evidence

**Purpose:** Retrieve reviewer comments mentioning `ltd`, their associated text passages, and exact PDF page references when available.

```cypher
MATCH (p:CLPlatform)-[:HAS_ANNOTATION]->(a:CLAnnotation)
      -[tag:REPORTS_CRITERION_CODE]->(c:CLCriterion)
WHERE c.code = 'ltd'
OPTIONAL MATCH (a)-[:EXACT_TEXT_IN_PAGE]->(pg:CLPage)
RETURN p.name AS platform,
       a.reviewer AS reviewer,
       c.code AS reviewer_tag,
       a.comment_text AS original_comment,
       tag.mapping_method AS method,
       pg.page AS exact_page_when_known,
       substring(a.anchor_text, 0, 190) AS original_annotation_excerpt,
       tag.legal_interpretation_verified AS legal_meaning_verified
LIMIT 10
```

Selected observed results:

| Platform | Reviewer Comment | Matched PDF Page |
| --- | --- | ---: |
| ABEMA | ltd -1 | Not established |
| Albicla | ltd -1 | 4 |
| Albicla | ltd -1; cnt_retr -1 | 5 |
| Adobe | ltd -1 | 11 |
| Amazon | ltd 0 | 6 |

![Annotation-to-Page Provenance](figures/neo4j_annotation_provenance.png)

*The visualization illustrates annotation-to-page relationships rather than the exact tabular output above.*

**Verification:** The graph supports relationship-based evidence retrieval while preserving the distinction between reviewer observations and verified page locations. Missing page matches remain unavailable rather than being fabricated.

## 9. Task Outputs & Transition to GraphRAG

| Resource | Contents |
| --- | --- |
| Executed Task 2 notebook | Complete source validation, graph construction, ingestion, and testing workflow |
| `figures/` | Original graph schema and Neo4j query visualizations |
| `results/` | Schema definitions, source audits, graph statistics, build timings, and query outputs |
| `Task2_Results.zip` | Complete exported graph artifacts and validation records |

Task 3 uses the existing Neo4j Aura graph together with the canonical Task 1 evidence to implement GraphRAG.

The constructed graph provides:

- Platform-specific evidence retrieval.
- Criterion-specific score interpretation.
- Relationship-based and multi-hop evidence retrieval.
- Exact aggregation over recorded evaluation scores.
- Source-traceable annotations and original PDF text.

---

**Outcome:** Task 2 successfully constructed and verified a source-grounded property graph containing 7,972 nodes and 22,663 relationships. The graph establishes the structured retrieval foundation for Task 3 without claiming independently verified legal interpretations or comparative RAG performance.
