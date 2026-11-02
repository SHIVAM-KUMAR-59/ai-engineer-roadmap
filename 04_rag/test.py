from pathlib import Path
from src.docs_qa.chunker import chunk_document

DATA_DIR = Path("data")

from src.docs_qa.embedder import Embedder

embedder = Embedder()
tokenizer = embedder.model.tokenizer
MAX_LENGTH = embedder.model.max_seq_length

for chunk_size, overlap in [(500, 100), (200, 40)]:
    chunks = []

    for file in DATA_DIR.glob("*.md"):
        text = file.read_text(encoding="utf-8")
        chunks.extend(
            chunk_document(text, file.name, chunk_size, overlap)
        )

    lengths = [
        len(tokenizer.encode(chunk.text, add_special_tokens=True))
        for chunk in chunks
    ]

    truncated = sum(length > MAX_LENGTH for length in lengths)

    print(f"\nConfiguration: {chunk_size}/{overlap}")
    print(f"Total chunks: {len(chunks)}")
    print(f"Chunks exceeding limit: {truncated}")
    print(f"Average WordPieces: {sum(lengths) / len(lengths):.1f}")
    print(f"Maximum WordPieces: {max(lengths)}")
    print(f"Truncation risk: {truncated / len(chunks) * 100:.1f}%")