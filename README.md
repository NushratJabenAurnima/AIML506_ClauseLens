# ClauseLens

A comparative evaluation of GraphRAG and Vector RAG for evidence-grounded Terms of Service (ToS) analysis.

## Project Overview

ClauseLens investigates how graph-based and vector-based retrieval perform across different question types using historical contractual documents, reviewer annotations, and structured assessments from 100 online platforms.

The project compares Neo4j Aura and ChromaDB under shared generation settings using three Qwen3 models and a 40-question benchmark.

## Technologies

- Python
- Neo4j Aura and Cypher
- ChromaDB
- Multilingual E5-small
- Qwen3-1.7B, Qwen3-4B and Qwen3-8B
- Qwen2.5-7B-Instruct
- Hugging Face Transformers
- Kaggle Notebooks
- LaTeX

## Repository Structure

| Task | Description |
|---|---|
| Task 01 | Dataset understanding and exploratory data analysis |
| Task 02 | Property graph design, construction and validation |
| Task 03 | GraphRAG implementation |
| Task 04 | Vector RAG implementation |
| Tasks 05–06 | Model selection, benchmark and comparative evaluation |
| Human Judge Validation | Independent validation of automated judge grades |
| Report | Experimental comparison, failure analysis and recommendations |

## Dataset

- Source: Mendeley Data, Version 3
- DOI: [10.17632/dtbj87j937.3](https://doi.org/10.17632/dtbj87j937.3)
- Licence: CC BY 4.0

The original dataset is available through its published source and is not redistributed in this repository.

## Experimental Scope

- 100 online platforms
- 7,972 graph nodes and 22,663 relationships
- 14,191 vector records
- 40 benchmark questions across five categories
- Three generator models
- 240 response attempts

## Key Findings

GraphRAG provides stronger aggregation performance and broader overall reference-source coverage. Vector RAG performs better on the evaluated multi-hop and semantic retrieval questions and achieves lower observed query latency.

The results are specific to the benchmark, implementation and deployment conditions.

## Reproducibility

The task-wise notebooks contain the implementation and saved execution outputs. Required data, dependencies and configuration details are documented in the corresponding notebooks.

Neo4j credentials must be supplied securely through Kaggle Secrets.

## Author

Nushrat Jaben Aurnima

AIML506 — East West University

## Disclaimer

ClauseLens analyzes historical Terms of Service evidence for academic research. It does not provide current legal advice or independent legal compliance assessments.
