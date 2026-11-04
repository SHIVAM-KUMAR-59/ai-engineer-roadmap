from sentence_transformers import CrossEncoder
from .chunker import Chunk

class Reranker:
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model = CrossEncoder(model_name)


    def rerank(self, query: str, chunks: list[Chunk], top_k: int = 5):
        query_document_pair = []

        for chunk in chunks:
            query_document_pair.append((query, chunk.text))

        scores = self.model.predict(query_document_pair)
        ranked_chunks = list(zip(scores, chunks))
        ranked_chunks.sort(key=lambda x: x[0], reverse=True)

        return [chunk for score, chunk in ranked_chunks[:top_k]]