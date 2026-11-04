# PostgreSQL Documentation QA

A retrieval-augmented generation (RAG) application for asking questions about PostgreSQL documentation. The project implements and evaluates a sequence of retrieval strategies, from a vector-search baseline to BM25, hybrid retrieval with Reciprocal Rank Fusion (RRF), and cross-encoder reranking.

The focus is not only on building a working question-answering system, but also on measuring how retrieval design choices affect the relevance and ranking of retrieved documentation.

## Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Setup](#setup)
- [Running the Application](#running-the-application)
- [Evaluation](#evaluation)
- [Versioned Experiments](#versioned-experiments)
  - [V1: Vector Retrieval Baseline](#v1-vector-retrieval-baseline)
  - [V2: Chunking Experiments](#v2-chunking-experiments)
  - [V3: BM25 Retrieval](#v3-bm25-retrieval)
  - [V4: Hybrid Retrieval](#v4-hybrid-retrieval)
  - [V5: Cross-Encoder Reranking](#v5-cross-encoder-reranking)
- [Evaluation Results](#evaluation-results)
- [Metrics and Limitations](#metrics-and-limitations)

## Overview

The application uses PostgreSQL Markdown documentation as its knowledge source. Documents are split into overlapping chunks, embedded, and indexed for retrieval. A user query is matched against those chunks, and the most relevant context is passed to a Groq-hosted language model to generate an answer.

The project was developed incrementally. Each version introduces or evaluates one retrieval change while retaining a common evaluation dataset, making it possible to compare the approaches.

## Architecture

The final experimental retrieval pipeline (V5) is:

1. Load the PostgreSQL Markdown documents.
2. Split the documents into chunks.
3. Generate dense embeddings for semantic retrieval.
4. Retrieve candidates independently with vector search and BM25.
5. Merge the ranked candidate lists with Reciprocal Rank Fusion.
6. Score the query and candidate text pairs with a cross-encoder.
7. Select the five highest-scoring chunks.
8. Pass the retrieved context to the language model to generate an answer.

The embedding and retrieval indexes are built in memory when the application starts. They are not persisted between runs.

## Technology Stack

| Component | Technology / Configuration |
|---|---|
| Language | Python |
| Knowledge source | PostgreSQL Markdown documentation |
| Chunking | Fixed-size chunks, 150 tokens with 30-token overlap |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` |
| Embedding dimension | 384 |
| Embedding model input limit | 256 tokens |
| Vector similarity | Cosine similarity using NumPy |
| Keyword retrieval | BM25 using `rank-bm25` |
| Hybrid fusion | Reciprocal Rank Fusion (RRF), constant `k = 60` |
| Reranking | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Answer generation | Groq API, `openai/gpt-oss-20b` |
| Index lifecycle | Built in memory at startup |

## Project Structure

```text
04_rag/
├── data/                       # PostgreSQL Markdown source documents
├── evaluations/
│   ├── qa_dataset.json         # Evaluation questions and expected sources
│   └── v5_results.json         # Latest experiment output
├── src/
│   └── docs_qa/
│       ├── loader.py           # Reads source documents and creates chunks
│       ├── chunker.py          # Fixed-size text chunking
│       ├── embedder.py         # Dense embedding generation
│       ├── retriever.py        # Vector similarity retrieval
│       ├── bm25_retriever.py   # BM25 keyword retrieval
│       ├── hybrid_retriever.py # RRF-based rank fusion
│       ├── reranker.py         # Cross-encoder reranking
│       ├── generator.py        # LLM answer generation
│       └── index_store.py      # Earlier index persistence implementation
├── main.py                     # Interactive question-answering application
├── eval.py                     # Retrieval evaluation pipeline
├── download_docs.py            # Downloads the source documentation
├── requirements.txt            # Python dependencies
└── .env                        # Local API credentials (not committed)
```

The structure above describes the files used by the project. If your local checkout has additional files or different evaluation-result filenames, retain those local files; the results directory is not required to run the application.

## Setup

### Prerequisites

- Python 3.10 or newer
- A Groq API key
- Internet access for downloading dependencies, models, and documentation

### 1. Clone the repository

```bash
git clone <repository-url>
cd <repository-directory>
```

Replace the placeholders with the repository URL and directory name.

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, activate it with:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure the API key

Create a `.env` file in the project root:

```env
API_KEY=your_groq_api_key
```

Do not commit `.env` or publish your API key. The application uses this key for answer generation.

### 5. Prepare the documentation

The application downloads the PostgreSQL Markdown documentation when the `data/` directory does not contain source Markdown files. If you prefer to download the documents before starting the application, run:

```bash
python download_docs.py
```

If the documents are already present in `data/`, this step is not necessary.

## Running the Application

With the virtual environment active and `.env` configured:

```bash
python main.py
```

The application loads the documents, creates chunks and embeddings, initializes its retriever, and starts an interactive question-and-answer session. Enter a question about PostgreSQL documentation at the prompt. Type `exit` to stop the session.

The first run may take longer because the embedding model needs to be downloaded and initialized.

## Evaluation

The evaluation pipeline measures retrieval quality independently of the generated answer. It uses the questions in `evaluations/qa_dataset.json` and compares the retrieval approaches against their expected source documents.

Run the evaluation script from the project root:

```bash
python eval.py
```

The V5 evaluation pipeline runs the vector, BM25, hybrid, and hybrid-plus-reranker comparisons and writes the latest output to:

```text
evaluations/v5_results.json
```

The result file contains per-question results and aggregate metrics. Keep copies of previous result files if you want to preserve experiment history before rerunning the script.

### Running and comparing individual versions

The current evaluation entry point is a comparison script, not a version-selecting command-line interface. A single run evaluates the supported retrieval variants and reports them separately. It does not currently provide commands such as `python eval.py --version v3`.

Use the following guide to isolate or reproduce each experiment:

| Version | Retrieval path to evaluate | Configuration |
|---|---|---|
| V1 | Vector retriever only | Dense embeddings, cosine similarity, top 5 |
| V2 | Vector retriever only | Repeat V1 with each chunk size and overlap configuration |
| V3 | Vector and BM25 separately | Same chunks and evaluation questions for both retrievers |
| V4 | Vector, BM25, and hybrid retriever | RRF combines the top 10 results from each retriever; return top 5 |
| V5 | Vector, BM25, hybrid, and reranked hybrid | Rerank up to 20 unique hybrid candidates and return top 5 |

For a controlled comparison, keep the evaluation dataset, source documents, and metric implementation unchanged. To rerun a single historical configuration, use the corresponding retriever in `eval.py` and pass the desired chunking parameters to the shared document loader. The V2 configurations are historical experiments; they are not all run automatically by the current V5 evaluation script.

### What to inspect in the output

- **Per-question results:** identify which questions improved or regressed.
- **Aggregate metrics:** compare Recall@5, Precision@5, and MRR across retrievers.
- **Retrieved source names:** check whether the expected source appears and where it is ranked.
- **Manual answer review:** inspect generated answers and citations separately. Retrieval metrics alone do not establish that an answer is correct or well-supported.

## Versioned Experiments

### V1: Vector Retrieval Baseline

V1 established the initial RAG pipeline:

1. Load and chunk the PostgreSQL documentation.
2. Generate dense embeddings with `all-MiniLM-L6-v2`.
3. Rank chunks using cosine similarity.
4. Select the top five chunks.
5. Provide the retrieved context to the language model for answer generation.

This version provides the baseline against which later retrieval changes are compared.

### V2: Chunking Experiments

V2 examined how chunk size and overlap affect retrieval quality and the embedding model's input limit. Three configurations were evaluated using the same five-question dataset.

| Chunk size / overlap | Chunks generated | Recall@5 | Precision@5 | MRR | Chunks exceeding 256 tokens |
|---|---:|---:|---:|---:|---:|
| 500 / 100 | 74 | 1.00 | 0.28 | 1.00 | 89.2% |
| 200 / 40 | 174 | 1.00 | 0.52 | 0.87 | 20.7% |
| 150 / 30 | 230 | 1.00 | 0.52 | 1.00 | 5.2% |

**Findings**

- The 500/100 configuration generated fewer chunks, but most chunks exceeded the embedding model's 256-token input limit.
- The 200/40 configuration improved Precision@5 and reduced the proportion of chunks at risk of truncation.
- The 150/30 configuration retained the same Precision@5 as 200/40, achieved an MRR of 1.00, and had the lowest truncation risk.

**Decision:** 150 tokens with 30 tokens of overlap became the baseline for subsequent experiments.

**How to test V2:** run the vector-retrieval evaluation with each chunk-size/overlap pair. Change the parameters supplied to the shared document loader, rebuild the chunks and embeddings for each run, and record the chunk count, retrieval metrics, and truncation measurement. Do not reuse embeddings generated from a different chunk configuration.

### V3: BM25 Retrieval

V3 introduced lexical retrieval using BM25 from the `rank-bm25` package.

The implementation tokenizes each chunk into lowercase word tokens, builds a BM25 index over the chunk collection, and ranks chunks based on query-term relevance. It uses the same 150/30 chunking baseline as vector retrieval.

| Metric | Vector retrieval | BM25 retrieval |
|---|---:|---:|
| Recall@5 | 1.00 | 0.80 |
| Precision@5 | 0.52 | 0.36 |
| MRR | 1.00 | 0.507 |

**Findings**

- Vector retrieval performed better on the current evaluation set.
- BM25 did not retrieve the expected source document for the multicolumn-index question within the top five.
- BM25 performed well on the partial-index question, with a per-question Precision@5 of 0.60.
- BM25 sometimes returned several chunks from the same source document, reducing source diversity.

**Conclusion:** BM25 did not outperform vector retrieval on this dataset. It remains useful as a complementary retrieval method because lexical matching can capture exact technical terms.

**How to test V3:** initialize the vector and BM25 retrievers over the same chunk collection. Run both against the same evaluation questions, with the same `top_k` value, and compare their per-question and aggregate metrics. This isolates the effect of changing the retrieval method without changing chunking.

### V4: Hybrid Retrieval

V4 combined vector and BM25 rankings using Reciprocal Rank Fusion. RRF combines ranked lists without requiring their raw scores to be calibrated to the same scale.

For a document \(d\), the fusion score is:

\[
\operatorname{RRF}(d) = \sum_{r \in R} \frac{1}{k + \operatorname{rank}_r(d)}
\]

The experiment used `k = 60`, retrieved up to ten candidates from each retriever, merged the rankings, and returned the top five unique chunks.

| Metric | Vector | BM25 | Hybrid |
|---|---:|---:|---:|
| Recall@5 | 1.00 | 0.80 | 1.00 |
| Precision@5 | 0.52 | 0.36 | 0.52 |
| MRR | 1.00 | 0.507 | 1.00 |

**Findings**

- Hybrid retrieval retained the vector retriever's aggregate metrics.
- It combined semantic and lexical rankings and improved the result for some individual queries.
- It did not improve the aggregate metrics over vector-only retrieval in this experiment.

**Conclusion:** RRF provides a straightforward way to combine complementary ranking signals, but this evaluation does not show an aggregate improvement over vector retrieval.

**How to test V4:** use the same vector and BM25 retrievers as V3, retrieve the configured candidate lists from both, and fuse their rankings with RRF. Compare the hybrid top five against the vector-only and BM25-only top five using the same evaluation dataset.

### V5: Cross-Encoder Reranking

V5 added a cross-encoder after hybrid retrieval. The selected model is `cross-encoder/ms-marco-MiniLM-L-6-v2`.

Unlike a bi-encoder, which embeds queries and documents separately, a cross-encoder scores a query and candidate text together. This makes it suitable for reranking a smaller candidate set after the initial retrieval stage.

**Pipeline**

1. Retrieve candidates using vector search and BM25.
2. Merge the rankings with RRF.
3. Select up to 20 unique hybrid candidates.
4. Score each query-candidate pair with the cross-encoder.
5. Return the five highest-scoring chunks.

| Metric | Vector | BM25 | Hybrid | Hybrid + reranker |
|---|---:|---:|---:|---:|
| Recall@5 | 1.00 | 0.80 | 1.00 | 1.00 |
| Precision@5 | 0.52 | 0.36 | 0.52 | 0.56 |
| MRR | 1.00 | 0.507 | 1.00 | 0.70 |

**Findings**

- Hybrid plus reranking achieved the highest aggregate Precision@5 in the experiment.
- Recall@5 remained at 1.00.
- MRR decreased from 1.00 to 0.70 compared with vector-only and hybrid retrieval.
- Reranking improved the index-only-scan question but reduced performance for the expression-index question.

**Conclusion:** reranking increased aggregate precision slightly, but did not improve every metric or every question. Its impact should therefore be assessed across multiple metrics and at the per-question level.

**How to test V5:** retrieve the hybrid candidate set, pass the query and candidate text pairs to the cross-encoder in a batch, sort candidates by the returned scores, and evaluate the top five. Compare this output with the unreranked hybrid top five. Keep the candidate-generation settings fixed so the comparison measures the effect of reranking.

## Evaluation Results

The latest experiment results are summarized below.

| Retriever | Recall@5 | Precision@5 | MRR |
|---|---:|---:|---:|
| Vector | 1.00 | 0.52 | 1.00 |
| BM25 | 0.80 | 0.36 | 0.507 |
| Hybrid (RRF) | 1.00 | 0.52 | 1.00 |
| Hybrid + cross-encoder | 1.00 | 0.56 | 0.70 |

On the current evaluation set, V5 achieved the highest Precision@5, while vector and hybrid retrieval achieved the highest MRR. No single approach was best on every metric.

## Metrics and Limitations

The evaluation dataset currently contains five questions, each associated with one expected source document. Relevance is therefore measured at the source-document level, not at the individual passage level.

- **Recall@5:** the fraction of expected source documents represented in the top five retrieved chunks.
- **Precision@5:** the fraction of the top five retrieved chunks that come from an expected source document.
- **MRR (Mean Reciprocal Rank):** the average reciprocal rank of the first retrieved chunk from an expected source document.

These metrics measure retrieval against the current source labels. They do not directly measure answer correctness, faithfulness, completeness, or citation quality. A retrieved chunk is counted as relevant when its source document matches the expected source, even if that particular chunk does not contain the ideal passage.

The results are preliminary because the dataset is small and uses document-level labels. A larger question set, passage-level relevance judgments, and a separate evaluation of generated answers would provide a stronger assessment.

---

The project concludes at V5. The experiments show the trade-offs between semantic retrieval, lexical retrieval, rank fusion, and reranking, while keeping the limitations of the evaluation explicit.
