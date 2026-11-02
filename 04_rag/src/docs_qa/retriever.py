from .chunker import Chunk
from .embedder import Embedder
import numpy

class Retriever:
    def __init__(self, chunks: list[Chunk], embeddings: numpy.ndarray, embedder: Embedder):
        self.chunks = chunks
        self.embeddings = embeddings
        self.embedder = embedder

    @staticmethod
    def calculate_cosine_similarity(vector_a, vector_b):
        dot_product = numpy.dot(vector_a, vector_b)
        magnitude_a = numpy.linalg.norm(vector_a)
        magnitude_b = numpy.linalg.norm(vector_b)
        similarity = dot_product / (magnitude_a + magnitude_b)

        return similarity

    def retrieve(self, query: str, top_k: int = 5) -> list[Chunk]:
        query_embedding = self.embedder.embed_text(query)
        scores = []

        for index, embedding in enumerate(self.embeddings):
            similarity_score = self.calculate_cosine_similarity(query_embedding, embedding)
            scores.append((index, similarity_score))

        scores.sort(key=lambda x:x[1], reverse=True)
        top_k_entries = scores[:top_k]
        relevant_chunks = []

        for entry in top_k_entries:
            chunk = self.chunks[entry[0]]
            relevant_chunks.append(chunk)

        return relevant_chunks