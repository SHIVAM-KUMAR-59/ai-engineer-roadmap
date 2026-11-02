from pathlib import Path
from .chunker import Chunk, chunk_document

def load_documents(data_dir: Path) -> list[Chunk]:
    files = data_dir.glob("*.md")
    all_chunks = []

    for file in files:
        document_text = file.read_text()
        file_name = file.name
        chunks = chunk_document(document_text, file_name)
        all_chunks.extend(chunks)

    return all_chunks