from pathlib import Path
from .chunker import Chunk, chunk_document


def load_documents(
    data_dir: Path,
    chunk_size: int = 150,
    overlap: int = 30
) -> list[Chunk]:

    files = data_dir.glob("*.md")
    all_chunks = []

    for file in files:
        document_text = file.read_text(encoding="utf-8")
        file_name = file.name

        chunks = chunk_document(
            document_text,
            file_name,
            chunk_size,
            overlap
        )

        all_chunks.extend(chunks)

    return all_chunks