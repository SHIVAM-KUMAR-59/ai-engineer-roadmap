import numpy
from .chunker import Chunk
from sentence_transformers import SentenceTransformer

class Embedder:
    def __init__(self):
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    def embed_chunks(self, chunks: list[Chunk]) -> numpy.ndarray:
        text_list = []
        for chunk in chunks:
            chunk_text = chunk.text
            text_list.append(chunk_text)

        embeddings = self.model.encode(text_list)
        return embeddings

    def embed_text(self, text: str) -> numpy.ndarray:
        embeddings = self.model.encode(text)
        return embeddings