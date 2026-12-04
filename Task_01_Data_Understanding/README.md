# Task 1 — Data Understanding & Exploratory Data Analysis

## 1. Objective

Explore the dataset, identify data quality issues, and prepare structured and textual evidence for GraphRAG and Vector RAG.

The analysis focuses on three complementary sources:

- **Structured evaluations:** Platform metadata, evaluation scores, and supporting quotations.
- **Original ToS documents:** Legal text extracted from Terms of Service PDFs.
- **Reviewer annotations:** Reviewer comments and the original text passages associated with those comments.

## 2. Dataset Exploration

| Metric | Result |
| --- | ---: |
| Online platforms | 100 |
| Industry sectors | 16 |
| Platforms with English documents | 87 |
| Platforms with Polish documents | 13 |
| Original CSV columns | 47 |
| Total source files | 303 |

### Source File Distribution

| File Type | Count | Contents |
| --- | ---: | --- |
| PDF | 101 | Original Terms of Service documents |
| DOCX | 199 | Annotated documents from two reviewers |
| CSV | 1 | Platform metadata, evaluation scores, and quotations |
| Excel | 2 | Supporting structured data and evaluation definitions |

### Platform Distribution by Sector

![Platform Distribution by Sector](figures/01_sector_counts.png)

### Data Quality Findings

| Identified Issue | Explanation |
| --- | --- |
| 101 PDFs for 100 platforms | The additional `PayU.pdf` remained unassigned to a platform record. |
| 199 reviewer documents instead of 200 | BLIK was missing its first reviewer document. The remaining 99 platforms had documents from both reviewers. |
| Inconsistent filenames | Seven platform records had candidate source mappings requiring alias review. |
| Missing effective dates | 20 platform records lacked effective dates. |

These findings highlight the importance of establishing reliable platform-to-document mappings and preserving missing information during data preparation.

## 3. Structured Evaluation Analysis

The dataset contains 24 evaluation criteria for 100 online platforms, resulting in 2,400 possible platform–criterion score combinations.

| Metric | Result |
| --- | ---: |
| Possible evaluation scores | 2,400 |
| Recorded scores | 2,145 |
| Missing scores | 255 |
| Recorded score coverage | 89.38% |
| Missing score rate | 10.63% |
| Criteria with complete coverage | 18 of 24 |
| Criteria with incomplete coverage | 6 of 24 |

Score coverage represents the percentage of available evaluation scores, not model accuracy or evaluation correctness.

### Criterion Coverage

![Evaluation Criterion Coverage](figures/04_criterion_coverage.png)

The six criteria with incomplete score coverage are:

| Criterion Code | Platforms with Recorded Scores | Coverage |
| --- | ---: | ---: |
| `interpret` | 12 of 100 | 12% |
| `recom` | 28 of 100 | 28% |
| `price_chg` | 75 of 100 | 75% |
| `IP` | 76 of 100 | 76% |
| `cnt_del` | 76 of 100 | 76% |
| `cnt_retr` | 78 of 100 | 78% |

### Key Discoveries

- Evaluation scores are represented by −1, 0, and 1, with different meanings depending on the evaluation criterion.
- A missing score indicates an unavailable evaluation and must not be interpreted as a recorded score of zero.
- Incomplete criterion coverage limits the available evidence for certain questions and cross-platform comparisons.

The original score definitions are preserved in the [evaluation codebook](results/evaluation_codebook.csv).

## 4. Textual Evidence Extraction

Textual evidence was extracted from the original PDFs, annotated DOCX files, and structured results CSV.

### Original ToS Documents

| Extracted Content | Count | Description |
| --- | ---: | --- |
| PDF documents | 101 | Individual original ToS files |
| PDF pages | 1,602 | Total pages across all 101 PDFs |
| PDF words | 764,713 | Total words extracted from the PDF documents |

These counts include the unassigned `PayU.pdf` and therefore describe the original PDF collection rather than the final platform-mapped document collection.

### Reviewer Annotations

| Extracted Content | Count | Description |
| --- | ---: | --- |
| Annotated DOCX documents | 199 | Individual documents from the two reviewers |
| Reviewer comments | 5,887 | Individual reviewer observations extracted from the DOCX documents |
| Comments with complete, nonempty text anchors | 5,886 | Reviewer comments associated with a complete, nonempty original text passage |
| Comments without complete, nonempty text anchors | 1 | Reviewer comment that did not satisfy the anchor completeness condition |

A **reviewer comment** contains an observation about a particular part of a ToS document. A **text anchor** is the original passage to which that observation refers.

Of the 5,887 extracted reviewer comments, 5,886 had complete, nonempty associated text passages. This count represents comments with text anchors, not the number of words, unique passages, or verified PDF page locations.

### Supporting CSV Quotations

A total of 200 individual nonempty quotations were extracted from the structured results CSV.

### Key Discoveries

- Original PDF text provides direct documentary evidence.
- Reviewer comments provide observations and interpretations of contractual passages.
- Text anchors identify the original passages discussed by reviewers.
- CSV quotations provide additional textual evidence recorded in the structured dataset.
- Extracting a reviewer text anchor does not establish its exact location in the original PDF.

These evidence types are preserved separately with traceable source identifiers.

## 5. Graph Schema & Design Foundation

The exploratory analysis identified meaningful connections between platforms, documents, reviewer annotations, evaluation criteria, and recorded scores.

All 100 platforms contain reviewer annotations and at least two distinct candidate criterion references associated with anchored text.

These relationships provide a foundation for connecting structured evaluations with textual evidence and investigating multi-hop retrieval.

### Graph Schema

![ClauseLens Property Graph Schema](figures/graph_schema.png)

*The resulting property graph schema is shown as a design reference. Its detailed design, provenance validation, and Neo4j implementation are covered in Task 2.*

### EDA-Driven Design Decisions

| EDA Discovery | Resulting Design Decision |
| --- | --- |
| Multiple evidence sources per platform | Preserve platform, document, page, and annotation entities separately. |
| Criterion-dependent score meanings | Represent evaluation criteria and score definitions explicitly. |
| Missing evaluation scores | Preserve missing values rather than assigning artificial scores. |
| Reviewer comments linked to original passages | Maintain annotation relationships and source provenance. |
| Potential connections between annotations and criteria | Support relationship-based and multi-hop evidence retrieval. |

Five preliminary multi-hop questions were prepared to investigate retrieval feasibility. These were development candidates, not the final evaluation benchmark.

## 6. Task Outputs

The executed notebook contains the complete data exploration, extraction, visualisation, and preparation workflow.

| Resource | Contents |
| --- | --- |
| Task 1 notebook | Complete executed analysis |
| [figures/](figures/) | EDA visualisations and graph schema reference |
| [results/](results/) | Selected analytical results and evaluation definitions 

### Selected Results

| File | Description |
| --- | --- |
| [criterion_coverage.csv](results/criterion_coverage.csv) | Recorded and missing score counts for each criterion |
| [score_distributions.csv](results/score_distributions.csv) | Distribution of recorded evaluation scores |
| [csv_missingness.csv](results/csv_missingness.csv) | Missing-value analysis across dataset fields |
| [evaluation_codebook.csv](results/evaluation_codebook.csv) | Evaluation criteria and score-specific definitions |
| [platform_source_mapping.csv](results/platform_source_mapping.csv) | Candidate mappings between platforms and source documents |
| [relationship_feasibility_eda.csv](results/relationship_feasibility_eda.csv) | Annotation coverage and potential graph relationships |

---

**Outcome:** Task 1 establishes a source-grounded data foundation by identifying data quality issues, extracting structured and textual evidence, and informing the subsequent graph and retrieval system design.
