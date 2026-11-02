import json
from pathlib import Path

import numpy
from .chunker import Chunk


def save_index(
    chunks: list[Chunk],
    embeddings: numpy.ndarray,
    index_dir: Path,
) -> None:
    index_dir.mkdir(parents=True, exist_ok=True)

    numpy.save(index_dir / "embeddings.npy", embeddings)

    chunks_data = [
        {
            "chunk_id": chunk.chunk_id,
            "source": chunk.source,
            "text": chunk.text,
            "token_count": chunk.token_count,
        }
        for chunk in chunks
    ]

    with (index_dir / "chunks.json").open("w", encoding="utf-8") as file:
        json.dump(chunks_data, file, ensure_ascii=False, indent=2)


def load_index(index_dir: Path) -> tuple[list[Chunk], numpy.ndarray]:
    embeddings = numpy.load(index_dir / "embeddings.npy")

    with (index_dir / "chunks.json").open("r", encoding="utf-8") as file:
        chunks_data = json.load(file)

    chunks = [Chunk(**item) for item in chunks_data]

    if len(chunks) != len(embeddings):
        raise ValueError(
            f"Index mismatch: {len(chunks)} chunks but {len(embeddings)} embeddings."
        )

    return chunks, embeddings