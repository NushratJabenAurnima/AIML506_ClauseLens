# Task 1 — Data Understanding and Exploratory Data Analysis

**ClauseLens | AIML506 — GraphRAG vs Vector RAG**

## Objective

Establish a reliable, source-grounded data foundation for answering questions about historical online-platform Terms of Service (ToS). This task examines the structured evaluations, original legal documents and reviewer annotations to identify data quality issues and assess their suitability for graph-based and vector-based retrieval.

## Dataset

[Annotated Terms of Service of 100 Online Platforms](https://doi.org/10.17632/dtbj87j937.3) — Mendeley Data, version 3, CC BY 4.0. The source records historical documents collected on 22 February 2022 (as described by the dataset authors).

| Source | Contents |
| --- | --- |
| Results CSV | Platform metadata, recorded evaluations and extracted quotations |
| Variable definitions workbook | Criterion definitions and score-specific meanings |
| Clear ToS PDFs | Original legal text with page-level provenance |
| Annotated ToS DOCX files | Comments and anchored passages from two reviewers |

## Workflow

1. Discover and inventory the original dataset files.
2. Load the platform records and extract the criterion-specific score dictionary.
3. Map platform names to PDF and reviewer filenames; flag uncertain aliases.
4. Analyse sector and language distributions, missing values and criterion coverage.
5. Extract PDF text by page, reviewer comments and their anchored passages, and CSV quotations with traceable evidence IDs.
6. Assess candidate relationships, prepare preliminary multi-hop questions and export canonical source tables for Task 2.

## Key findings

| Measure | Observed result |
| --- | ---: |
| Platforms / sectors | 100 / 16 |
| Languages | 87 English, 13 Polish |
| Original source files | 303 |
| Original CSV columns | 47 |
| Original PDFs / extracted pages | 101 / 1,602 |
| PDF-extracted words | 764,713 |
| Reviewer DOCX files | 199 (99 + 100) |
| Extracted reviewer comments | 5,887 |
| Comments with complete, nonempty anchors | 5,886 |
| Nonempty CSV quotations | 200 |
| Evaluative criteria | 24 |
| Recorded / missing score values | 2,145 / 255 (of 2,400) |
| Automated validation checks | 12/12 passed |

### Core discoveries and design implications

| Discovery | Implication for the next stages |
| --- | --- |
| Structured evaluations and original text provide complementary evidence. | Preserve both score records and textual evidence rather than relying on either alone. |
| Scores of −1, 0 and 1 have criterion-dependent meanings. | Store the original codebook; never interpret scores as universal sentiment or convert missing values to zero. |
| Six criteria have incomplete coverage; `interpret` (12%) and `recom` (28%) have the lowest coverage. | Represent missing information explicitly to support evidence-aware answers and abstention. |
| One PDF (`PayU.pdf`) is unassigned, and one platform (BLIK) lacks its first reviewer file. Seven platform rows contain candidate filename aliases. | Validate source mappings before graph construction; do not assume file counts equal platform counts. |
| All 100 platforms have reviewer annotations and at least two distinct anchored criterion-tag candidates; 99 have both reviewer files. | Investigate multi-hop retrieval through platform, annotation and criterion links, subject to provenance validation. |
| PDF text and reviewer anchors may not match exactly. | Preserve independent source identifiers and avoid unsupported page citations. |

## Outputs

The executed Task 1 notebook and `Task1_Results.zip` capture the analysis. Key exports inside the results archive include:

| Export | Purpose |
| --- | --- |
| `canonical_platform_master.csv` | Platform metadata and candidate source mappings |
| `canonical_pdf_page_index.csv`, `pdf_page_evidence.jsonl` | Page identifiers and extracted PDF text |
| `canonical_annotation_index.csv`, `annotated_comment_evidence.jsonl` | Reviewer comments and anchored evidence |
| `platform_criterion_scores.csv`, `evaluation_codebook.csv` | Recorded scores, missingness and criterion meanings |
| `csv_pullout_evidence.jsonl` | Original quotations extracted from the results CSV |
| `criterion_coverage.csv`, `csv_missingness.csv`, `figures/` | EDA summaries and visualisations |
| `REVIEW_filename_aliases.csv`, `REVIEW_annotation_spotcheck.csv` | Source-review inputs |
| `five_multihop_candidate_questions.csv` | Five preliminary questions with evidence IDs, not validated benchmark gold questions |
| `critical_checks.csv`, `reproducibility.json` | Validation results and execution metadata |

## Reproduction and scope

Run the notebook with the original dataset attached in Kaggle (ZIP or extracted folder). The recorded run used Python 3.13.18, pandas, NumPy, Matplotlib, pypdf and CPU execution; no GPU is required. The notebook automatically discovers the source and exports its results.

All 12 automated checks passed. Filename aliases and annotation spot-checks remained flagged for review at the end of Task 1. The original PDF counts include the unassigned PayU document. Candidate criterion tags are not independently verified legal judgements, and these historical documents do not establish current platform policies.

**Handoff to Task 2:** The canonical tables, evidence IDs and review files provide the inputs for provenance validation, property-graph design and Neo4j Aura ingestion. Task 1 establishes data readiness; it does not measure GraphRAG or Vector RAG performance.
