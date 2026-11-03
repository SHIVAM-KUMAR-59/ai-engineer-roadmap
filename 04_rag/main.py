
import subprocess
import sys
from pathlib import Path

from src.docs_qa.embedder import Embedder
from src.docs_qa.generator import Generator
from src.docs_qa.loader import load_documents
from src.docs_qa.retriever import Retriever
from src.docs_qa.bm25_retriever import BM25Retriever
from src.docs_qa.hybrid_retriever import HybridRetriever


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def print_banner() -> None:
    print("\n" + "=" * 55)
    print("          PostgreSQL Documentation QA")
    print("=" * 55)
    print("Ask questions about PostgreSQL using its official docs.")
    print("Retrieval: Hybrid Search (Vector + BM25 + RRF)")
    print("Type 'exit' or 'quit' to stop.")
    print("-" * 55)


def download_documents() -> None:
    markdown_files = list(DATA_DIR.glob("*.md"))

    if markdown_files:
        print(f"[1/4] Found {len(markdown_files)} existing Markdown documents. Skipping download.")
        return

    print("[1/4] No documents found. Downloading PostgreSQL documentation...\n")

    downloader = BASE_DIR / "download_docs.py"
    subprocess.run(
        [sys.executable, str(downloader)],
        cwd=BASE_DIR,
        check=True,
    )

    markdown_files = list(DATA_DIR.glob("*.md"))
    if not markdown_files:
        raise RuntimeError("No Markdown documents were downloaded.")

    print(f"\n      Documents downloaded: {len(markdown_files)}")


def build_retriever() -> HybridRetriever:
    """Load documents and build vector, BM25, and hybrid retrievers."""

    print("[2/4] Loading and chunking documents...")

    chunks = load_documents(DATA_DIR)

    if not chunks:
        raise RuntimeError("No document chunks were generated.")

    document_count = len({chunk.source for chunk in chunks})

    print(f"      Documents loaded : {document_count}")
    print(f"      Chunks generated : {len(chunks)}")

    print("\n[3/4] Loading embedding model...")
    embedder = Embedder()

    print("      Generating document embeddings...")
    embeddings = embedder.embed_chunks(chunks)

    print(f"      Embedding matrix : {embeddings.shape}")

    vector_retriever = Retriever(chunks, embeddings, embedder)
    bm25_retriever = BM25Retriever(chunks)

    hybrid_retriever = HybridRetriever(
        vector_retriever,
        bm25_retriever
    )

    print("      Vector retriever ready.")
    print("      BM25 retriever ready.")
    print("      Hybrid retriever ready.")

    return hybrid_retriever


def main() -> None:
    try:
        print_banner()

        download_documents()

        retriever = build_retriever()

        print("\n[4/4] Initializing answer generator...")
        generator = Generator()
        print("      Groq client ready.")

        print("\n" + "=" * 55)
        print("              SYSTEM READY")
        print("=" * 55)

        while True:
            try:
                query = input("\nYou: ").strip()
            except EOFError:
                break

            if query.lower() in {"exit", "quit"}:
                break

            if not query:
                print("Please enter a question.")
                continue

            try:
                print("\nSearching documentation...")
                chunks = retriever.retrieve(query, top_k=5)

                if not chunks:
                    print("No relevant documentation chunks were found.")
                    continue

                sources = sorted({chunk.source for chunk in chunks})

                print(f"Retrieved {len(chunks)} relevant chunks.")
                print("Generating answer...\n")

                answer = generator.generate(query, chunks)

                print("-" * 55)
                print("ANSWER")
                print("-" * 55)
                print(answer)

                print("\n" + "-" * 55)
                print("RETRIEVED SOURCES")
                for source in sources:
                    print(f"  - {source}")
                print("-" * 55)

            except Exception as exc:
                print(f"\nRequest failed: {exc}")
                print("Please try again.")

    except KeyboardInterrupt:
        print("\n\nInterrupted.")

    except Exception as exc:
        print(f"\nStartup failed: {exc}")
        sys.exit(1)

    finally:
        print("\nPostgreSQL Docs QA stopped.")


if __name__ == "__main__":
    main()