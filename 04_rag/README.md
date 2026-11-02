# PostgreSQL Documentation QA

A RAG application that answers questions about PostgreSQL documentation. This project explores how chunking, vector search, keyword search, hybrid retrieval, and reranking affect retrieval quality and answer accuracy.

## Contents

- [Project Setup](#project-setup)
- [Current Stack](#current-stack)
- [Version Roadmap](#version-roadmap)
- [Experiment Observations](#experiment-observations)

## Project Setup

**Requirements:** Python 3.10+, a Groq API key, and internet access.

```bash
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install numpy tiktoken sentence-transformers groq python-dotenv
```

Create a `.env` file in the project root:

```env
API_KEY=your_groq_api_key
```

Run the application:

```bash
python main.py
```

The application downloads the documentation if no Markdown files exist in `data/`. It then chunks the documents, generates embeddings in memory, and starts the interactive QA loop.

Run the evaluation script with:

```bash
python eval.py
```

## Current Stack

| Component | Configuration |
|---|---|
| Language | Python |
| Documents | PostgreSQL Markdown documentation |
| Chunking | `tiktoken`, 500 tokens, 100-token overlap |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Embedding dimensions | 384 |
| Vector search | NumPy cosine similarity |
| Retrieval | Top-5 chunks |
| Generation | Groq API — `openai/gpt-oss-20b` |
| Index storage | In-memory; rebuilt on startup |

## Version Roadmap

| Version | Approach | Status |
|---|---|---|
| V1 | Fixed-size chunks, vector embeddings, cosine similarity, top-5 retrieval, answer generation | Complete |
| V2 | Compare chunk sizes, overlap, and structure-aware chunking | Planned |
| V3 | Add BM25 and compare keyword-only against vector-only retrieval | Planned |
| V4 | Combine BM25 and vector rankings using Reciprocal Rank Fusion (RRF) | Planned |
| V5 | Rerank top 20–30 hybrid candidates with a cross-encoder; retain top 5 | Planned |
| V6 | Classify and analyze failures across the pipeline | Planned |

## Experiment Observations

Use the same evaluation questions across versions wherever possible. Record retrieval metrics and manually inspect answer quality.

| Version | Recall@5 | Precision@5 | MRR | Answer Quality / Observations |
|---|---:|---:|---:|---|
| V1 | 1.000 | 0.280 | 1.000 | Baseline: expected source found for all five questions; inspect irrelevant chunks and generated answers. |
| V2 | — | — | — | Pending chunking experiments. |
| V3 | — | — | — | Pending BM25 vs. vector comparison. |
| V4 | — | — | — | Pending hybrid retrieval experiment. |
| V5 | — | — | — | Pending cross-encoder reranking experiment. |
| V6 | — | — | — | Pending failure classification and analysis. |

**Metric definitions**
- **Recall@5:** Whether relevant passages appear in the top five results.
- **Precision@5:** Fraction of the top five results that are relevant.
- **MRR:** Reciprocal rank of the first relevant result, averaged across questions.

The V1 results come from an initial five-question evaluation using expected source filenames as the relevance criterion. They are preliminary and do not measure answer correctness directly. Passage-level labels are needed for more reliable precision measurements.

### V6 Failure Categories

1. **Not retrieved:** The relevant passage was not found.
2. **Ranked low:** The passage was retrieved but did not reach the final top five.
3. **Model ignored evidence:** Relevant context was supplied, but the answer was incorrect or unsupported.
4. **Unanswerable:** The available documentation did not provide enough evidence.

---

The goal is to measure each improvement against the V1 baseline and identify which retrieval strategy works best for different question types.