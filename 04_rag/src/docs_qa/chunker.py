from dataclasses import dataclass
import tiktoken

@dataclass
class Chunk:
    """Class for representing chunks of the document"""
    chunk_id: int
    source: str
    text: str
    token_count: int


def chunk_document(document_text: str, source_filename: str, chunk_size: int = 500, overlap: int = 100) -> list[Chunk]:
    if (chunk_size <= 0):
        raise ValueError("Chunk size must be greater than 0.")

    if (overlap < 0):
        raise ValueError("Overlap must be non-negative.")

    if (overlap >= chunk_size):
        raise ValueError("Overlap must be less than chunk size.")
    
    encoder = tiktoken.get_encoding("o200k_base")
    tokens = encoder.encode(document_text)
    step = chunk_size - overlap
    chunks = []

    for i in range (0, len(tokens), step):
        chunk_tokens = tokens[i:(i + chunk_size)]
        chunk_text = encoder.decode(chunk_tokens)

        chunk = Chunk(
            chunk_id=f"{source_filename}_{i}",
            source=source_filename,
            text=chunk_text,
            token_count=len(chunk_tokens)
        )

        chunks.append(chunk)


    return chunks