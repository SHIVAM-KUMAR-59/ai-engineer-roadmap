from .chunker import Chunk

class HybridRetriever:
    def __init__(self, vector_retriever, bm25_retriever):
        self.vector_retriever = vector_retriever
        self.bm25_retriever = bm25_retriever


    def retrieve(self, query: str, top_k: int = 5) -> list[Chunk]:
        vector_results = self.vector_retriever.retrieve(query, 10)
        bm25_results = self.bm25_retriever.retrieve(query, 10)

        scores = {}
        chunks_by_id = {}

        # Process vector results
        for rank, chunk in enumerate(vector_results, start=1):
            chunk_id = chunk.chunk_id
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (60 + rank)
            chunks_by_id[chunk_id] = chunk

        # Process BM25 results
        for rank, chunk in enumerate(bm25_results, start=1):
            chunk_id = chunk.chunk_id
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (60 + rank)
            chunks_by_id[chunk_id] = chunk

        # Sort chunks by their combined RRF scores
        sorted_ids = sorted(
            scores,
            key=lambda chunk_id: scores[chunk_id],
            reverse=True
        )

        return [chunks_by_id[chunk_id] for chunk_id in sorted_ids[:top_k]]