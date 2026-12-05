# ClauseLens

**A Comparative Evaluation of GraphRAG and Vector RAG for Evidence-Grounded Terms of Service Analysis**

## Project Overview

ClauseLens investigates how graph-based and vector-based retrieval perform when answering questions about historical Terms of Service (ToS) across 100 online platforms.

The project compares **GraphRAG using Neo4j Aura** and **Vector RAG using ChromaDB** under shared generation and evaluation settings to identify their strengths, limitations, and computational trade-offs across different question types.

## Dataset

**Annotated Terms of Service of 100 Online Platforms**

The dataset combines original contractual documents, reviewer annotations, and structured evaluations based on European Union consumer law.

- **Source:** Mendeley Data, Version 3
- **Licence:** CC BY 4.0
- **Dataset:** [Download Original Dataset](https://data.mendeley.com/datasets/dtbj87j937/3)
- **Dataset paper:** [Pałka et al. (2024), Data in Brief](https://doi.org/10.1016/j.dib.2024.110136)
- **Dataset DOI:** [10.17632/dtbj87j937.3](https://doi.org/10.17632/dtbj87j937.3)

## Project at a Glance

| Component | Scale |
| --- | ---: |
| Online platforms | 100 |
| Industry sectors | 16 |
| Evaluation criteria | 24 |
| Reviewer annotations | 5,887 |
| Knowledge graph nodes | 7,972 |
| Knowledge graph relationships | 22,663 |
| Vector evidence records | 14,191 |
| Benchmark questions | 40 |
| Generator models | 3 |
| Experimental response attempts | 240 |

## Project Workflow

```mermaid
flowchart TD
    A["Task 1: Data Preparation"] --> B["Task 2: Graph Construction"]
    B --> C["Task 3: GraphRAG"]
    A --> D["Task 4: Vector RAG"]
    C --> E["Tasks 5-6: Evaluation"]
    D --> E
    E --> F["Final Research Report"]
```

## Repository Structure

Each task folder contains its executed notebook, technical documentation, and relevant supporting outputs.

| Task | Implementation & Outcomes |
| --- | --- |
| [Task 01 — Data Understanding](Task_01_Data_Understanding/) | Dataset exploration, evidence extraction, missing-value analysis, source mapping, and canonical data preparation. |
| [Task 02 — Graph Model Design](Task_02_Graph_Model/) | Property graph schema, source validation, Neo4j construction, structural audits, and Cypher verification queries. |
| [Task 03 — GraphRAG](Task_03_GraphRAG/) | Entity linking, graph traversal, structured aggregation, semantic evidence ranking, and grounded answer generation. |
| [Task 04 — Vector RAG](Task_04_VectorRAG/) | Text chunking, multilingual embeddings, persistent ChromaDB indexing, and metadata-filtered similarity retrieval. |
| [Tasks 05–06 — Comparative Evaluation](Task_05_06_Benchmark_Evaluation/) | Model selection, benchmark execution, retrieval and answer evaluation, model ablation, efficiency analysis, and failure diagnostics. |
| [Final Research Report](Report/) | Complete research methodology, experimental findings, limitations, and recommendations. |

## Experimental Design

Both retrieval architectures are evaluated using the same 40-question benchmark, containing eight questions from each category:

- Single-hop
- Multi-hop
- Aggregation
- Semantic
- Unanswerable

Three Qwen3 generators (1.7B, 4B, and 8B) are evaluated under shared generation settings, producing 240 response attempts.

The evaluation measures retrieval quality, answer correctness, evidence faithfulness, citation validity, refusal behaviour, and computational efficiency.

## Key Findings

### Primary Results — Qwen3-8B

| Metric | GraphRAG | Vector RAG |
| --- | ---: | ---: |
| Recall@5 | **66.67%** | 59.03% |
| Precision@5 | 17.50% | **20.83%** |
| Automated judge correctness | **85.53%** | 77.50% |
| Confirmed correct aggregation answers | **6/8** | 0/8 |
| Refusal accuracy | 100% | 100% |
| Median query latency | 9.63 s | **4.87 s** |

### Research Insights

- **GraphRAG** provides stronger single-hop retrieval, broader reference-source coverage, and better population-level aggregation.
- **Vector RAG** achieves higher multi-hop and semantic recall and lower observed query latency.
- Retrieving sufficient evidence does not guarantee a correct generated answer.
- Automated judge scores and valid citations do not independently establish factual correctness.

The findings favour question-aware retrieval selection rather than universal superiority of either architecture.

## Technology Stack

| Component | Technology |
| --- | --- |
| Programming | Python |
| Graph database | Neo4j Aura, Cypher |
| Vector database | ChromaDB |
| Embeddings | Multilingual E5-small |
| Answer generation | Qwen3-1.7B, Qwen3-4B, Qwen3-8B |
| Automated evaluation | Qwen2.5-7B-Instruct |
| ML framework | Hugging Face Transformers, PyTorch |
| Execution environment | Kaggle Notebooks |
| Research documentation | LaTeX |

## Reproducibility

The task-wise notebooks, exported Python modules, benchmark, execution outputs, and configuration manifests support reproducibility.

- Obtain the original dataset through its published Mendeley source.
- Execute the notebooks in task order, using the corresponding upstream artifacts.
- Configure Neo4j credentials securely through Kaggle Secrets.
- Reuse the exported graph and persistent vector index for comparative evaluation.

## Research Limitations

The findings are limited by the benchmark size, differences in retrieval capabilities and deployment environments, and automated judge inconsistencies. Independent human–judge agreement was not measured.

## Author

**Nushrat Jaben Aurnima**

AIML506 — East West University

---

*ClauseLens is an academic research project based on historical Terms of Service evidence. It does not provide current legal advice or independent legal compliance assessments.*
