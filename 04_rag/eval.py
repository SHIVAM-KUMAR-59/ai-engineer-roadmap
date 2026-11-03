import json
from pathlib import Path

from src.docs_qa.embedder import Embedder
from src.docs_qa.loader import load_documents
from src.docs_qa.retriever import Retriever
from src.docs_qa.bm25_retriever import BM25Retriever
from src.docs_qa.hybrid_retriever import HybridRetriever


BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
INDEX_DIR = BASE_DIR / "index"
DATASET_PATH = BASE_DIR / "evaluations" / "qa_dataset.json"
TOP_K = 5


def measure_truncation(chunks, embedder):
    lengths = [
        len(embedder.model.tokenizer.encode(chunk.text, add_special_tokens=True))
        for chunk in chunks
    ]

    limit = embedder.model.max_seq_length
    exceeding = sum(length > limit for length in lengths)

    print(f"Total chunks: {len(lengths)}")
    print(f"Chunks exceeding {limit} tokens: {exceeding}")
    print(f"Truncation risk: {exceeding / len(lengths) * 100:.1f}%")


def load_retriever(chunk_size: int, overlap: int):
    print("\n[1/4] Loading documents and creating chunks...", flush=True)

    embedder = Embedder()
    print("      Embedder loaded.", flush=True)

    chunks = load_documents(DATA_DIR, chunk_size, overlap)
    bm25_retriever = BM25Retriever(chunks)

    print(f"      Created {len(chunks)} chunks.", flush=True)
    measure_truncation(chunks, embedder)

    print("[2/4] Generating embeddings...", flush=True)
    embeddings = embedder.embed_chunks(chunks)
    print(f"      Embeddings generated: {embeddings.shape}", flush=True)

    print("[3/4] Building retriever...", flush=True)
    retriever = Retriever(chunks, embeddings, embedder)
    print("      Retriever ready.", flush=True)

    print("[4/4] Building hybrid retriever...", flush=True)
    hybrid_retriever = HybridRetriever(retriever, bm25_retriever)
    print("     Hybrid Retriever ready.", flush=True)

    return retriever, bm25_retriever, hybrid_retriever


def evaluate_question(retriever, item: dict) -> dict:
    expected_sources = set(item["expected_sources"])
    results = retriever.retrieve(item["question"], top_k=TOP_K)

    retrieved_sources = [chunk.source for chunk in results]
    relevant_count = sum(
        source in expected_sources for source in retrieved_sources
    )

    # Source-level recall: did retrieval find each expected source?
    recall = (
        len(set(retrieved_sources) & expected_sources) / len(expected_sources)
        if expected_sources
        else 0.0
    )

    precision = relevant_count / TOP_K if TOP_K else 0.0

    reciprocal_rank = 0.0
    for rank, source in enumerate(retrieved_sources, start=1):
        if source in expected_sources:
            reciprocal_rank = 1 / rank
            break

    return {
        "question": item["question"],
        "expected_sources": sorted(expected_sources),
        "retrieved_sources": retrieved_sources,
        "recall_at_5": recall,
        "precision_at_5": precision,
        "reciprocal_rank": reciprocal_rank,
    }


def main():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not dataset:
        print("Evaluation dataset is empty.")
        return

    chunk_size = 150
    overlap = 30

    print(f"\n========== Chunking: {chunk_size}/{overlap} ==========")

    vector_retriever, bm25_retriever, hybrid_retriever = load_retriever(
        chunk_size, overlap
    )

    retrievers = {
        "vector": vector_retriever,
        "bm25": bm25_retriever,
        "hybrid": hybrid_retriever
    }

    all_results = {}

    for name, retriever in retrievers.items():
        print(f"\n========== {name.upper()} RETRIEVAL ==========")

        results = []

        for index, item in enumerate(dataset, start=1):
            print(
                f"\nEvaluating question {index}/{len(dataset)}...",
                flush=True,
            )

            result = evaluate_question(retriever, item)
            results.append(result)

            print(f"\nQuestion: {result['question']}")
            print(f"Expected sources: {result['expected_sources']}")
            print(f"Retrieved sources: {result['retrieved_sources']}")
            print(f"Recall@5: {result['recall_at_5']:.2f}")
            print(f"Precision@5: {result['precision_at_5']:.2f}")
            print(f"Reciprocal rank: {result['reciprocal_rank']:.2f}")

        count = len(results)

        summary = {
            "mean_recall_at_5": sum(
                r["recall_at_5"] for r in results
            ) / count,
            "mean_precision_at_5": sum(
                r["precision_at_5"] for r in results
            ) / count,
            "mrr": sum(
                r["reciprocal_rank"] for r in results
            ) / count,
        }

        print(f"\n========== {name.upper()} SUMMARY ==========")
        print(f"Questions evaluated: {count}")
        print(f"Mean Recall@5: {summary['mean_recall_at_5']:.3f}")
        print(f"Mean Precision@5: {summary['mean_precision_at_5']:.3f}")
        print(f"MRR: {summary['mrr']:.3f}")

        all_results[name] = {
            "chunk_size": chunk_size,
            "overlap": overlap,
            "questions": results,
            "summary": summary,
        }

    # output_path = BASE_DIR / "evaluations" / "results.json" 
    output_path = BASE_DIR / "evaluations" / "hybrid_results.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(all_results, file, indent=2, ensure_ascii=False)

    print(f"\nDetailed results saved to {output_path}")


if __name__ == "__main__":
    main()