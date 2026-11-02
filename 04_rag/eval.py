import json
from pathlib import Path

from src.docs_qa.embedder import Embedder
from src.docs_qa.index_store import load_index, save_index
from src.docs_qa.loader import load_documents
from src.docs_qa.retriever import Retriever


BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
INDEX_DIR = BASE_DIR / "index"
DATASET_PATH = BASE_DIR / "evaluations" / "qa_dataset.json"
TOP_K = 5


def load_retriever() -> Retriever:
    embeddings_path = INDEX_DIR / "embeddings.npy"
    chunks_path = INDEX_DIR / "chunks.json"

    embedder = Embedder()

    if embeddings_path.exists() and chunks_path.exists():
        chunks, embeddings = load_index(INDEX_DIR)
    else:
        chunks = load_documents(DATA_DIR)
        embeddings = embedder.embed_chunks(chunks)
        save_index(chunks, embeddings, INDEX_DIR)

    return Retriever(chunks, embeddings, embedder)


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

    retriever = load_retriever()
    results = []

    for item in dataset:
        result = evaluate_question(retriever, item)
        results.append(result)

        print(f"\nQuestion: {result['question']}")
        print(f"Expected sources: {result['expected_sources']}")
        print(f"Retrieved sources: {result['retrieved_sources']}")
        print(f"Recall@5: {result['recall_at_5']:.2f}")
        print(f"Precision@5: {result['precision_at_5']:.2f}")
        print(f"Reciprocal rank: {result['reciprocal_rank']:.2f}")

    count = len(results)
    if count == 0:
        print("Evaluation dataset is empty.")
        return

    print("\n========== Overall Results ==========")
    print(f"Questions evaluated: {count}")
    print(
        f"Mean Recall@5: "
        f"{sum(r['recall_at_5'] for r in results) / count:.3f}"
    )
    print(
        f"Mean Precision@5: "
        f"{sum(r['precision_at_5'] for r in results) / count:.3f}"
    )
    print(
        f"MRR: "
        f"{sum(r['reciprocal_rank'] for r in results) / count:.3f}"
    )

    output_path = BASE_DIR / "evaluations" / "results.json"
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)

    print(f"\nDetailed results saved to {output_path}")


if __name__ == "__main__":
    main()