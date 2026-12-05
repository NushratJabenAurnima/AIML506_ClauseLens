# Tasks 5–6 — LLM Selection, Benchmarking & Comparative Evaluation

## 1. Objective

Evaluate and compare GraphRAG (Neo4j Aura) and Vector RAG (ChromaDB) for historical Terms of Service (ToS) analysis under a shared experimental framework.

The evaluation investigates three central questions:

- How effectively does each retrieval architecture identify relevant source evidence?
- How accurately do the language models generate answers from the retrieved evidence?
- How do question type, model size, and computational cost influence system performance?

## 2. Benchmark Design

A fixed benchmark of 40 manually prepared and verified questions was constructed using the original dataset and its associated evidence.

| Question Category | Questions | Evaluation Purpose |
| --- | ---: | --- |
| Single-hop | 8 | Retrieve a specific platform-level fact or recorded evaluation. |
| Multi-hop | 8 | Combine information from multiple related evidence sources. |
| Aggregation | 8 | Calculate population-level counts, comparisons, intersections, and unions. |
| Semantic | 8 | Retrieve relevant contractual passages from natural-language questions. |
| Unanswerable | 8 | Identify insufficient evidence and evaluate appropriate refusal. |
| **Total** | **40** | |

Each benchmark record contains the question, reference answer, required answer components, source information, evidence identifiers, and supporting excerpts.

Reference answers were verified against the historical source dataset rather than generated solely by an LLM.

## 3. Experimental Framework

```mermaid
flowchart TD
    A["40 Questions"] --> B["GraphRAG"]
    A --> C["Vector RAG"]
    B --> D["Graph Evidence"]
    C --> E["Vector Evidence"]
    D --> F["Shared Generation"]
    E --> F
    F --> G["Qwen3 1.7B"]
    F --> H["Qwen3 4B"]
    F --> I["Qwen3 8B"]
    G --> J["Evaluation"]
    H --> J
    I --> J
    J --> K["Metrics and Findings"]
```

### Experimental Consistency

Both systems use the same benchmark, underlying source collection, embedding model, generation prompt, generator configurations, and evaluation procedures.

| Experimental Component | Configuration |
| --- | --- |
| Retrieval architectures | GraphRAG and Vector RAG |
| Embedding model | `intfloat/multilingual-e5-small` |
| Generator models | Qwen3-1.7B, Qwen3-4B, Qwen3-8B |
| Primary generator | Qwen3-8B |
| Evaluation judge | Qwen2.5-7B-Instruct |
| Maximum evidence items | 5 |
| Combined prompt and generation budget | 4,096 tokens |
| Maximum output tokens | 384 |
| Quantization | 4-bit NF4 with double quantization |
| Compute precision | FP16 |
| Decoding | Greedy, sampling disabled |
| Thinking mode | Disabled |
| Random seed | 506 |
| Execution environment | Kaggle Tesla T4 |

Evidence is retrieved once per question and architecture, then reused across the three generator sizes. This avoids repeated retrieval introducing additional variation into the model-size comparison.

### Execution Coverage

| Measure | Result |
| --- | ---: |
| Benchmark questions | 40 |
| Retrieval architectures | 2 |
| Generator configurations | 3 |
| Retrieval executions | 80 |
| Response attempts | 240 |
| Valid JSON responses | 236 |
| Valid automated judge evaluations | 228 |

All 240 question–architecture–generator combinations were executed.

## 4. Evaluation Methodology

The evaluation separates retrieval performance, answer quality, evidence grounding, refusal behaviour, and computational efficiency.

| Metric | What It Measures |
| --- | --- |
| Hit@5 | Whether at least one relevant reference source appears among the retrieved evidence. |
| Recall@5 | The proportion of required reference sources covered by retrieval. |
| Precision@5 | The proportion of the five ranked evidence positions containing relevant evidence. |
| MRR | How early the first relevant evidence item appears in the ranked results. |
| Exact Match | Whether the generated answer matches the reference under the implemented normalisation rules. |
| Token F1 | Word-token overlap between the generated and reference answers. |
| Judge correctness | Mean automated correctness grade based on the reference answer and required information. |
| Faithfulness | The proportion of factual claims supported by the evidence shown to the generator. |
| Citation-ID validity | Whether generated citation identifiers correspond to the supplied evidence. |
| Refusal accuracy | Whether unanswerable questions are appropriately refused. |
| False refusal rate | How often answerable questions are incorrectly refused. |
| Entity-linking performance | GraphRAG's ability to identify reference platforms and criteria. |
| Efficiency | Retrieval latency, generation latency, query latency, context size, and measured construction cost. |

Ranked retrieval metrics are calculated over the 24 single-hop, multi-hop, and semantic questions. Aggregation source coverage and refusal behaviour are evaluated separately.

The automated judge assigns correctness grades of 0, 1, or 2, representing incorrect, partially correct, and fully correct answers. These grades are normalised to percentages.

Invalid or unavailable judge outputs are excluded from judge-score calculations and reported separately.

## 5. Primary Results — Qwen3-8B

### Overall Performance

| Metric | GraphRAG | Vector RAG |
| --- | ---: | ---: |
| Hit@5 | 75.00% | 75.00% |
| Recall@5 | **66.67%** | 59.03% |
| Precision@5 | 17.50% | **20.83%** |
| MRR | **0.507** | 0.451 |
| Exact Match | 20.00% | 20.00% |
| Token F1 | **24.77%** | 23.57% |
| Automated judge correctness | **85.53%** | 77.50% |
| Faithfulness | 94.23% | **95.45%** |
| Citation-ID validity | 62.96% | **65.22%** |
| Refusal accuracy | 100.00% | 100.00% |
| False refusal rate | **15.63%** | 28.13% |
| Confirmed correct aggregation answers | **6/8** | 0/8 |
| Median retrieval latency | 5.026 s | **0.048 s** |
| Median generation latency | 5.071 s | **4.824 s** |
| Median query latency | 9.63 s | **4.87 s** |
| Mean context tokens | **697.68** | 797.93 |

Bold values indicate favourable observed results, not statistically established superiority. Metrics use their respective eligibility conditions and may have different sample sizes.

### Key Findings

- GraphRAG retrieves broader reference-source coverage and achieves higher automated judge correctness.
- Vector RAG retrieves a higher proportion of relevant ranked evidence and achieves lower observed query latency.
- Both systems correctly refuse all eight unanswerable questions with Qwen3-8B.
- GraphRAG incorrectly refuses five answerable questions, while Vector RAG incorrectly refuses nine.
- Both systems achieve 20% Exact Match, entirely from correct refusals in the primary-model runs. Exact Match therefore provides limited discrimination between their answerable-question performance.

## 6. Performance by Question Type

### Retrieval Quality

| Question Type | GraphRAG Recall@5 | Vector RAG Recall@5 |
| --- | ---: | ---: |
| Single-hop | **87.50%** | 37.50% |
| Multi-hop | 37.50% | **52.08%** |
| Semantic | 75.00% | **87.50%** |

GraphRAG performs strongly on single-hop structured questions. However, Vector RAG achieves higher multi-hop and semantic recall.

The expected multi-hop advantage of GraphRAG was not observed in this benchmark. Entity-linking errors and evidence-selection limitations remain possible contributing factors.

### Answer Correctness — Qwen3-8B

| Question Type | GraphRAG | Vector RAG |
| --- | ---: | ---: |
| Single-hop | 85.71% | **87.50%** |
| Multi-hop | 68.75% | **100.00%** |
| Aggregation | **100.00%** | 12.50% |
| Semantic | 75.00% | **87.50%** |
| Unanswerable | 100.00% | 100.00% |

These percentages represent automated judge scores, not independently human-verified accuracy.

### Aggregation Performance

| Diagnostic | GraphRAG | Vector RAG |
| --- | ---: | ---: |
| Mean aggregation source coverage | 100.00% | 0.38% |
| Confirmed correct numerical answers | 6/8 | 0/8 |
| Automated judge correctness | 100.00% | 12.50% |

GraphRAG retrieves complete structured score records and calculates population-level results. Vector RAG retrieves a limited number of semantically relevant records, which may not represent the full population.

Although the automated judge awarded GraphRAG full aggregation credit, only six of the eight answers contained confirmed correct numerical results.

This distinction demonstrates why numerical verification is necessary even when retrieval coverage and automated judge scores are high.

## 7. Model-Size Ablation

Three Qwen3 generator sizes were evaluated using the same retrieved evidence within each architecture.

### Automated Judge Correctness

| Generator | GraphRAG | Vector RAG |
| --- | ---: | ---: |
| Qwen3-1.7B | 61.76% | 63.16% |
| Qwen3-4B | 78.21% | 71.79% |
| Qwen3-8B | 85.53% | 77.50% |

Both architectures show higher observed automated correctness scores with larger generators.

### Paired Comparison

To reduce the influence of unavailable judge results, a separate comparison includes only questions with valid grades from both architectures within each generator configuration.

| Generator | Paired Questions | GraphRAG | Vector RAG | Difference |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-1.7B | 32 | 62.50% | 65.63% | −3.13 pp |
| Qwen3-4B | 38 | 78.95% | 71.05% | +7.89 pp |
| Qwen3-8B | 38 | 85.53% | 76.32% | +9.21 pp |

The difference represents GraphRAG minus Vector RAG in percentage points.

Vector RAG has a small paired-score advantage at 1.7B, while GraphRAG leads at 4B and 8B.

These results describe observed performance across the tested checkpoints. They do not establish a causal model-size effect, particularly because the paired question sets differ across generator sizes.

## 8. Computational Efficiency

### Query Latency

| Generator | GraphRAG | Vector RAG |
| --- | ---: | ---: |
| Qwen3-1.7B | 8.51 s | **2.75 s** |
| Qwen3-4B | 11.28 s | **7.13 s** |
| Qwen3-8B | 9.63 s | **4.87 s** |

Vector RAG achieves lower observed median query latency across all three generator configurations.

### Measured Database Construction Cost

| Component | GraphRAG | Vector RAG |
| --- | ---: | ---: |
| Total measured construction time | 55.92 s | 102.54 s |
| Execution condition | Existing graph MERGE/check | Fresh vector index population |
| Database deployment | Remote Neo4j Aura | Local ChromaDB |

The construction measurements represent different initial conditions and must not be interpreted as a controlled fresh-build speed comparison.

Similarly, remote database access and local vector search introduce deployment differences into retrieval latency measurements.

## 9. Failure Analysis

Five representative Qwen3-8B failure cases were examined to distinguish retrieval errors, generation errors, and evaluation errors.

| Question | System | Observed Failure | Identified Limitation |
| --- | --- | --- | --- |
| MH-02 | GraphRAG | Retrieved unrelated criteria instead of the required Discord account-termination evidence. | Criterion linking and retrieval failure. |
| AG-05 | Vector RAG | Reported four platforms instead of the correct population count of 66. | Retrieved evidence did not cover the required population. |
| AG-07 | GraphRAG | Reported an arbitration count of 12 instead of 17 despite sufficient evidence. | Incorrect interpretation of retrieved score classifications. |
| AG-08 | GraphRAG | Refused despite retrieved evidence explicitly providing the correct count of 73. | False refusal despite sufficient evidence. |
| SE-03 | GraphRAG | Retrieved the relevant Dropbox PDF page but failed to include the required overdue-payment clause in the displayed excerpt. | Passage-selection limitation. |

The automated judge awarded full credit to the incorrect AG-07 and AG-08 responses.

These cases demonstrate that retrieving the correct source does not guarantee that the required passage reaches the model, and sufficient evidence does not guarantee a correct generated answer.

## 10. Automated Judge Reliability

The evaluation includes an audit of the original judge outputs rather than silently correcting inconsistent grades.

| Audit Finding | Count |
| --- | ---: |
| Binary accuracy and graded correctness conflicts | 15 |
| Full-credit answers with an incorrect refusal action | 14 |
| Full-credit answers with confirmed numerical mismatches | 4 |
| Unavailable or invalid judge evaluations | 12 |

Audit flags may overlap and should not be added together as a count of unique failures.

The original automated judge grades are preserved in the exported results.

The benchmark questions and reference answers were manually prepared and verified. However, independent human grading of generated answers and human–judge agreement measurement were not completed.

Consequently, automated judge correctness must not be interpreted as independently established factual accuracy.

## 11. Research Findings & Practical Implications

The results indicate that retrieval suitability depends on the question type.

| Application | More Suitable Observed Approach | Reason |
| --- | --- | --- |
| Structured platform assessments | GraphRAG | Explicit platform–criterion relationships and stronger single-hop source recall. |
| Population-level aggregation | GraphRAG | Complete structured score retrieval and deterministic counting. |
| Descriptive contractual questions | Vector RAG | Stronger observed semantic recall. |
| Multi-source questions | Vector RAG in this benchmark | Higher observed multi-hop recall, despite GraphRAG's relationship-based design. |
| Latency-sensitive retrieval | Vector RAG | Lower observed query latency in the tested deployment. |

Neither architecture consistently guarantees correct answers.

GraphRAG requires stronger entity linking, targeted passage selection, and numerical answer verification. Vector RAG requires broader evidence coverage for questions involving complete populations or structured aggregation.

A question-aware hybrid retrieval router is a potential future extension, not an evaluated component of this study.

## 12. Limitations

- The benchmark contains only 40 questions, with eight questions per category.
- One recorded execution was conducted per experimental configuration.
- GraphRAG and Vector RAG use different evidence granularity and aggregation capabilities.
- Equal evidence-item limits do not guarantee equal information coverage.
- Remote Neo4j and local ChromaDB deployments confound database latency comparisons.
- Database construction measurements have different initial conditions.
- Source-ID overlap provides an approximate measure of retrieval relevance.
- Citation-ID validity does not guarantee factual correctness or claim-level support.
- Automated judge inconsistencies and the absence of measured human–judge agreement limit answer-quality conclusions.
- Findings apply to the historical source dataset and do not establish current platform policies or independent legal conclusions.

## 13. Experimental Outputs & Reproducibility

The executed evaluation notebook and exported benchmark results preserve the experimental configuration, retrieved evidence, generated answers, evaluation scores, and diagnostic records.

| Output Category | Contents |
| --- | --- |
| Benchmark | 40 questions, reference answers, required concepts, and evidence identifiers. |
| Experiment configuration | Shared parameters, model settings, execution status, and reproducibility manifests. |
| Raw experimental outputs | Retrieved evidence, generated responses, execution logs, and original judge results. |
| Evaluation metrics | Overall results, question-category results, entity-linking metrics, and model-size comparisons. |
| Efficiency measurements | Retrieval, generation, query latency, context size, and database construction costs. |
| Diagnostic results | Aggregation verification, judge audits, failure cases, and error analysis. |
| Figures | Retrieval comparisons, model ablation, refusal outcomes, and quality–latency trade-offs. |

The final experiment records dataset and benchmark fingerprints, code checksums, model revisions, package versions, and random seed settings to support reproducibility.

---

**Conclusion:** ClauseLens demonstrates that GraphRAG and Vector RAG offer complementary capabilities for historical Terms of Service analysis. GraphRAG is particularly useful for structured retrieval and aggregation with numerical verification, while Vector RAG provides stronger semantic discovery and lower observed latency. The results support question-aware retrieval selection rather than universal superiority of either architecture.
