import json
from pathlib import Path

from src.docs_qa.embedder import Embedder
from src.docs_qa.chunker import chunk_document
from src.docs_qa.retriever import Retriever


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


def load_retriever(chunk_size: int, overlap: int) -> Retriever:
    print("\n[1/4] Loading documents and creating chunks...", flush=True)

    embedder = Embedder()
    print("      Embedder loaded.", flush=True)
    chunks = []

    files = list(DATA_DIR.glob("*.md"))
    print("Markdown files found:", len(files), flush=True)

    for file in DATA_DIR.glob("*.md"):
        print("Loading:", file.name, flush=True)
        print("Reading file...", flush=True)
        document_text = file.read_text(encoding="utf-8")

        print(f"Read {len(document_text)} characters.", flush=True)
        print("Chunking file...", flush=True)
        file_chunks = chunk_document(
            document_text, file.name, chunk_size, overlap
        )

        print(f"file: {file.name} chunked successfully")
        chunks.extend(file_chunks)

    print(f"      Created {len(chunks)} chunks.", flush=True)
    measure_truncation(chunks, embedder)

    print("[2/4] Generating embeddings...", flush=True)
    embeddings = embedder.embed_chunks(chunks)
    print(f"      Embeddings generated: {embeddings.shape}", flush=True)

    print("[3/4] Building retriever...", flush=True)
    retriever = Retriever(chunks, embeddings, embedder)
    print("      Retriever ready.", flush=True)

    return retriever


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

    configurations = [
        (500, 100),
        (200, 40),
        (150, 30),
    ]

    all_results = {}
    for chunk_size, overlap in configurations:
        print(f"\n========== Chunking: {chunk_size}/{overlap} ==========")

        retriever = load_retriever(chunk_size, overlap)
        results = []

        for index, item in enumerate(dataset, start=1):
            print(
                f"\n[4/4] Evaluating question {index}/{len(dataset)}...",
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

        all_results[f"{chunk_size}_{overlap}"] = results

    output_path = BASE_DIR / "evaluations" / "results.json"
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(all_results, file, indent=2, ensure_ascii=False)

    print(f"\nDetailed results saved to {output_path}")


if __name__ == "__main__":
    main()