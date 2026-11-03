# PostgreSQL Documentation QA

A RAG application that answers questions about PostgreSQL documentation. This project explores how chunking, vector search, keyword search, hybrid retrieval, and reranking affect retrieval quality and answer accuracy.

## Contents

- [Project Setup](#project-setup)
- [Current Stack](#current-stack)
- [Version Roadmap](#version-roadmap)
- [Experiment Observations](#experiment-observations)
- [V2 — Chunking Experiments](#v2--chunking-experiments)
- [V6 — Failure Categories](#v6--failure-categories)

## Project Setup

### Requirements

- Python 3.10+
- Groq API key
- Internet access

### Installation

```bash
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install numpy sentence-transformers groq python-dotenv
```

Create a `.env` file in the project root:

```env
API_KEY=your_groq_api_key
```

### Run the application

```bash
python main.py
```

The application downloads the PostgreSQL documentation if no Markdown files exist in `data/`. It then chunks the documents, generates embeddings in memory, and starts the interactive QA loop.

Run the evaluation script:

```bash
python eval.py
```

## Current Stack

| Component | Configuration |
|---|---|
| Language | Python |
| Documents | PostgreSQL Markdown documentation |
| Chunking | Fixed-size, 150 tokens, 30-token overlap |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Embedding dimensions | 384 |
| Embedding input limit | 256 tokens |
| Vector search | NumPy cosine similarity |
| Retrieval | Top-5 chunks |
| Generation | Groq API — `openai/gpt-oss-20b` |
| Index storage | In-memory; rebuilt on startup |

## Version Roadmap

| Version | Approach | Status |
|---|---|---|
| V1 | Fixed-size chunking, vector embeddings, cosine similarity, top-5 retrieval, answer generation | Complete |
| V2 | Compare fixed chunk sizes, overlap, and embedding truncation | Complete |
| V3 | Add BM25 and compare keyword-only against vector-only retrieval | Complete |
| V4 | Combine BM25 and vector rankings using Reciprocal Rank Fusion (RRF) | Next |
| V5 | Rerank top 20–30 hybrid candidates with a cross-encoder; retain top 5 | Planned |
| V6 | Classify and analyze failures across the retrieval and generation pipeline | Planned |

## Experiment Observations

Use the same evaluation questions across versions wherever possible. Record retrieval metrics and manually inspect answer quality.

| Version | Recall@5 | Precision@5 | MRR | Answer Quality / Observations |
|---|---:|---:|---:|---|
| V1 | 1.000 | 0.280 | 1.000 | Initial vector retrieval baseline |
| V2 (500/100) | 1.000 | 0.280 | 1.000 | 89.2% embedding truncation risk |
| V2 (200/40) | 1.000 | 0.520 | 0.867 | 20.7% embedding truncation risk |
| V2 (150/30) | 1.000 | 0.520 | 1.000 | 5.2% embedding truncation risk; selected baseline |
| V3 | — | — | — | Pending BM25 experiment |
| V4 | — | — | — | Pending hybrid retrieval |
| V5 | — | — | — | Pending cross-encoder reranking |
| V6 | — | — | — | Pending failure analysis |

### Metric Definitions

- **Recall@5:** Fraction of expected source documents represented in the top five retrieved chunks.
- **Precision@5:** Fraction of the top five retrieved chunks belonging to an expected source document.
- **MRR (Mean Reciprocal Rank):** Average reciprocal rank of the first relevant result across evaluation questions.

**Evaluation note:** The initial dataset contains five questions, each associated with one expected source document. Precision is calculated at the source-document level, counting every retrieved chunk from the expected document as relevant. These metrics are preliminary and do not directly measure answer correctness. Passage-level relevance labels and a larger evaluation dataset are needed for more reliable measurements.

## V2 — Chunking Experiments

Compared three fixed-size chunking configurations to evaluate their impact on retrieval quality and embedding truncation.

### Experimental Results

| Chunk Size / Overlap | Total Chunks | Recall@5 | Precision@5 | MRR | Truncation Risk |
|:---|---:|---:|---:|---:|---:|
| 500 / 100 | 74 | 1.00 | 0.28 | 1.00 | 89.2% |
| 200 / 40 | 174 | 1.00 | 0.52 | 0.87 | 20.7% |
| 150 / 30 | 230 | 1.00 | 0.52 | 1.00 | 5.2% |

### Observations

- **500/100:** Produced fewer chunks, but 89.2% exceeded the embedding model's 256-token input limit, resulting in substantial truncation.
- **200/40:** Improved precision from 0.28 to 0.52 and reduced truncation risk to 20.7%.
- **150/30:** Achieved the same precision as 200/40, perfect Recall@5 and MRR, and the lowest truncation risk at 5.2%.
- Smaller chunks improved retrieval precision while reducing the amount of content lost through embedding-model truncation.

### Conclusion

Selected **150 tokens with 30 tokens of overlap** as the current chunking baseline.

This configuration provided the best balance between retrieval quality and embedding input constraints among the three tested configurations.

**Evaluation note:** The dataset contained five questions, each associated with one expected source document. Precision was calculated at the source-document level, counting each retrieved chunk from the expected document as relevant. These results are preliminary and require validation with a larger evaluation dataset.

## V3 — BM25 Keyword Retrieval

Implemented BM25 (Best Matching 25) keyword-based retrieval using the `rank-bm25` library and compared it against the existing vector retrieval baseline.

### Implementation

- Added a separate `BM25Retriever` implementation.
- Used regular-expression-based tokenization to convert text into lowercase word tokens.
- Built a BM25 index over the existing document chunks.
- Used the same 150-token chunk size and 30-token overlap as vector retrieval.
- Evaluated both retrievers using the same five questions and source-document-level metrics.

### Experimental Results

| Metric | Vector Retrieval | BM25 Retrieval |
|---|---:|---:|
| Recall@5 | 1.000 | 0.800 |
| Precision@5 | 0.520 | 0.360 |
| MRR | 1.000 | 0.507 |

### Observations

- **Vector retrieval performed better overall**, achieving perfect Recall@5 and MRR across the five evaluation questions.
- **BM25 failed to retrieve the expected source for the multicolumn-index question** within the top five results.
- **BM25 performed well on partial-index queries**, achieving Precision@5 of 0.60.
- BM25 sometimes retrieved multiple chunks from the same source document, reducing source diversity in the top-five results.
- The experiment demonstrates that keyword matching and semantic similarity have different retrieval strengths.

### Conclusion

Vector retrieval outperformed standalone BM25 on the current evaluation dataset.

However, BM25 remains valuable because exact keyword matching can complement semantic retrieval, particularly for technical terminology.

These results motivate the next experiment: **V4 — Hybrid Retrieval**, combining BM25 and vector search using Reciprocal Rank Fusion (RRF).

### Evaluation Note

Results are based on five questions and source-document-level relevance labels. They are preliminary and should not be treated as evidence of general retrieval superiority.

### V4 — Hybrid Retrieval with Reciprocal Rank Fusion

Implemented hybrid retrieval by combining semantic vector search and BM25 keyword search using Reciprocal Rank Fusion (RRF).

**Configuration**
- Chunk size: 150 tokens
- Overlap: 30 tokens
- Vector retrieval: Top 10
- BM25 retrieval: Top 10
- RRF constant: 60
- Final results: Top 5

**Results**

| Metric | Vector | BM25 | Hybrid |
|---|---:|---:|---:|
| Recall@5 | 1.00 | 0.80 | 1.00 |
| Precision@5 | 0.52 | 0.36 | 0.52 |
| MRR | 1.00 | 0.507 | 1.00 |

**Observations**
- Hybrid retrieval retained the vector retriever's overall performance.
- RRF improved retrieval for certain queries, particularly expression indexes.
- BM25 alone performed worse than semantic retrieval on this evaluation dataset.
- Hybrid retrieval did not produce an overall metric improvement over vector search.

**Conclusion**

RRF successfully combines semantic and lexical rankings. However, the current evaluation does not demonstrate an overall improvement over vector-only retrieval. A larger, passage-level evaluation dataset is needed for stronger conclusions.

## V6 — Failure Categories

The following categories will be used to classify retrieval and generation failures:

1. **Not retrieved:** The relevant passage was not found in the retrieved results.
2. **Ranked low:** The relevant passage was retrieved but did not reach the final top five.
3. **Model ignored evidence:** Relevant context was supplied, but the generated answer was incorrect or unsupported.
4. **Unanswerable:** The available documentation did not provide enough evidence to answer the question.

---

The goal is to measure each improvement against the V1 baseline and identify which retrieval strategy works best for different question types.